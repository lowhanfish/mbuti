"""
Pengaman jaringan.

`AddressProxy`: semua sambungan peramban (termasuk pengalihan dan sumber daya halaman)
lewat perantara lokal yang menyelesaikan nama host, menolak alamat jaringan internal, lalu
menyambung ke alamat yang sudah diperiksa, sehingga DNS tidak bisa ditukar di tengah jalan.

`RequestGate`: hanya mengizinkan permintaan yang mengubah data saat masuk atau pada langkah
yang disetujui, dan menolak halaman di luar alamat terdaftar. Pesan login otomatis (token SSO
dan perpanjangan sesi aplikasi) selalu diteruskan: tanpa itu aplikasi dengan sesi tersimpan
macet di layar pemuatnya atau langsung mengeluarkan pengguna sesudah masuk.
"""

import asyncio
import contextlib
import ipaddress
import json
import re
import socket
from collections.abc import Iterator
from urllib.parse import parse_qs, urlsplit

from playwright.async_api import Error as PlaywrightError

from app.core.config import settings
from app.services.vault.addresses import DEFAULT_PORTS, origin_of

READ_METHODS = {"GET", "HEAD", "OPTIONS"}
# Alamat token OAuth/OpenID, mis. Keycloak .../protocol/openid-connect/token
TOKEN_PATH = re.compile(r"/(openid-connect|oauth2?)/token$")
# Hanya perpanjangan dan penukaran token login; bukan pendaftaran atau pencabutan
TOKEN_GRANTS = {"refresh_token", "authorization_code"}
# Perpanjangan sesi milik aplikasi, mis. ASN Digital PUT /api/refresh {"refresh_token": ...}
REFRESH_PATH = re.compile(r"/(refresh|refresh[-_]?token|token/refresh)/?$", re.IGNORECASE)
# Isi yang boleh ada: hanya tanda login, tanpa data lain
SESSION_FIELDS = {"refresh_token", "refreshtoken", "token", "grant_type", "client_id"}
TOKEN_FIELDS = {"refresh_token", "refreshtoken", "token"}
BUFFER = 65536
HEADER_LIMIT = 65536
CONNECT_SECONDS = 5
# Server pengembang Next.js baru mengaktifkan halaman bila sambungan pembaruan ini terbuka
DEV_SOCKET_PATHS = {"/_next/hmr", "/_next/webpack-hmr"}
LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1"}
FORBIDDEN = b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"


def request_origin(url: str) -> str:
    """Asal sebuah permintaan; kosong bila tidak bisa dibaca dengan pasti."""
    parts = urlsplit(url)
    scheme = {"ws": "http", "wss": "https"}.get(parts.scheme, parts.scheme)
    if scheme not in DEFAULT_PORTS or not parts.hostname:
        return ""
    netloc = parts.netloc.rsplit("@", 1)[-1]
    try:
        return origin_of(f"{scheme}://{netloc}/")
    except ValueError:
        return ""


def is_public(address: str) -> bool:
    try:
        ip = ipaddress.ip_address(address.split("%")[0])
    except ValueError:
        return False
    mapped = getattr(ip, "ipv4_mapped", None)
    if mapped is not None:
        ip = mapped
    return ip.is_global and not ip.is_multicast


def local_targets(origins: frozenset[str]) -> set[tuple[str, int]]:
    """
    Alamat internal yang tetap boleh: hanya di luar produksi, dan hanya yang terdaftar di
    brankas (mis. aplikasi tiruan di localhost).
    """
    if settings.APP_ENV == "production":
        return set()
    found = set()
    for origin in origins:
        parts = urlsplit(origin)
        found.add((parts.hostname, parts.port or DEFAULT_PORTS[parts.scheme]))
    return found


async def resolve(host: str, port: int) -> list[str] | None:
    """Alamat-alamat IP sebuah nama host, atau None bila namanya tidak ditemukan."""
    try:
        found = await asyncio.get_running_loop().getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        return None
    return list(dict.fromkeys(item[4][0] for item in found)) or None


def allowed(host: str, port: int, addresses: list[str], local: set[tuple[str, int]]) -> bool:
    if (host.lower(), port) in local:
        return True
    # Satu saja alamat internal sudah cukup untuk menolak
    return all(is_public(a) for a in addresses)


async def connect_first(
    addresses: list[str], port: int
) -> tuple[asyncio.StreamReader, asyncio.StreamWriter]:
    """
    Sambung ke alamat pertama yang menjawab. Satu nama bisa punya alamat IPv6 dan IPv4
    sementara hanya salah satunya yang dilayani (mis. `localhost`).
    """
    failure: OSError = OSError("Tidak ada alamat.")
    for address in addresses:
        try:
            return await asyncio.wait_for(asyncio.open_connection(address, port), CONNECT_SECONDS)
        except OSError as exc:
            failure = exc
    raise failure


class AddressProxy:
    """Perantara HTTP sederhana di 127.0.0.1, satu per sesi peramban."""

    def __init__(self, origins: frozenset[str]):
        self._local = local_targets(origins)
        self._server: asyncio.Server | None = None
        self._tasks: set[asyncio.Task] = set()
        self.refused: list[str] = []
        # Sesudah skrip role dijalankan: hanya host yang sudah pernah dipakai halaman
        self.hosts: set[str] = set()
        self.sealed = False
        # Gangguan jaringan, untuk catatan worker: nama host yang tidak ditemukan dan
        # tujuan yang tidak bisa disambungi
        self.unresolved: list[str] = []
        self.unconnected: list[str] = []

    async def __aenter__(self) -> "AddressProxy":
        self._server = await asyncio.start_server(self._accept, "127.0.0.1", 0, limit=HEADER_LIMIT)
        return self

    async def __aexit__(self, *_) -> None:
        self._server.close()
        for task in list(self._tasks):
            task.cancel()
        await asyncio.gather(*self._tasks, return_exceptions=True)

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self._server.sockets[0].getsockname()[1]}"

    async def _accept(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        task = asyncio.current_task()
        self._tasks.add(task)
        try:
            await self._serve(reader, writer)
        except (OSError, ValueError, asyncio.IncompleteReadError, asyncio.LimitOverrunError):
            pass
        finally:
            self._tasks.discard(task)
            writer.close()

    async def _serve(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        head = await reader.readuntil(b"\r\n\r\n")
        lines = head.decode("latin-1").split("\r\n")
        method, target, version = lines[0].split(" ", 2)
        tunnel = method == "CONNECT"
        parts = urlsplit(f"//{target}" if tunnel else target)
        host, port = parts.hostname, parts.port or (443 if tunnel else 80)
        sealed_out = self.sealed and host not in self.hosts
        addresses = await resolve(host, port) if host and not sealed_out else None
        if host and addresses is None and not sealed_out:
            self.unresolved.append(host)
        if (
            addresses is None
            or not allowed(host, port, addresses, self._local)
            or (not tunnel and parts.scheme != "http")
        ):
            self.refused.append(host or "")
            writer.write(
                b"HTTP/1.1 403 Forbidden\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
            )
            await writer.drain()
            return
        self.hosts.add(host)
        try:
            upstream_reader, upstream = await connect_first(addresses, port)
        except OSError:
            self.unconnected.append(f"{host}:{port}")
            raise
        try:
            if tunnel:
                writer.write(b"HTTP/1.1 200 Connection Established\r\n\r\n")
                await writer.drain()
            else:
                path = parts.path or "/"
                if parts.query:
                    path = f"{path}?{parts.query}"
                headers = [
                    line
                    for line in lines[1:]
                    if line
                    and line.split(":", 1)[0].lower() not in ("proxy-connection", "connection")
                ]
                # Satu permintaan per sambungan, agar tiap tujuan selalu diperiksa
                request = [f"{method} {path} {version}", *headers, "Connection: close", "", ""]
                upstream.write("\r\n".join(request).encode("latin-1"))
            await asyncio.gather(_pipe(reader, upstream), _pipe(upstream_reader, writer))
        finally:
            upstream.close()


async def _pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    with contextlib.suppress(OSError):
        while data := await reader.read(BUFFER):
            writer.write(data)
            await writer.drain()
    writer.close()


def _fields(body: str) -> dict[str, str] | None:
    """Kolom isi berbentuk JSON datar atau formulir; None bila bentuknya lain."""
    try:
        found = json.loads(body)
    except ValueError:
        pairs = parse_qs(body, keep_blank_values=True)
        if not pairs or any(len(values) != 1 for values in pairs.values()):
            return None
        return {key: values[0] for key, values in pairs.items()}
    if not isinstance(found, dict) or not all(isinstance(v, str) for v in found.values()):
        return None
    return found


def is_login_request(request) -> bool:
    """
    Pesan login otomatis yang menjaga sesi dan tidak mengubah data aplikasi: penukaran token
    SSO, atau perpanjangan sesi yang isinya hanya tanda login.
    """
    method = request.method.upper()
    path = urlsplit(request.url).path
    token_path = method == "POST" and TOKEN_PATH.search(path)
    refresh_path = method in ("POST", "PUT", "PATCH") and REFRESH_PATH.search(path)
    if not (token_path or refresh_path):
        return False
    try:
        body = request.post_data or ""
    except (PlaywrightError, UnicodeDecodeError):
        return False
    fields = _fields(body)
    if not fields:
        return False
    grant = fields.get("grant_type")
    if token_path:
        return grant in TOKEN_GRANTS
    keys = {key.lower() for key in fields}
    return keys <= SESSION_FIELDS and bool(keys & TOKEN_FIELDS) and grant in (None, "refresh_token")


def _is_top_level(request) -> bool:
    try:
        return request.frame.parent_frame is None
    except PlaywrightError:
        # Halaman pertama sebuah jendela baru: bingkainya belum ada
        return True


class RequestGate:
    """Dipasang pada context peramban. Nilai bawaannya: hanya membaca."""

    def __init__(self, origins: frozenset[str]):
        self.origins = origins
        self._permitted = False
        # Permintaan yang sedang berjalan
        self.active: set = set()
        # Permintaan mengubah data ke aplikasi: yang ditahan dan yang diteruskan
        self.blocked_writes = 0
        self.writes = 0
        self.failed_status: int | None = None
        self.blocked_pages: list[str] = []
        # Sesudah skrip role dijalankan, tujuan baru di luar alamat terdaftar diputus: halaman
        # tidak bisa dipakai menyelundupkan data keluar
        self.seen: set[str] = set()
        self.sealed = False

    @contextlib.contextmanager
    def permit(self) -> Iterator[None]:
        self._permitted = True
        try:
            yield
        finally:
            self._permitted = False

    def reset(self) -> None:
        self.blocked_writes = self.writes = 0
        self.failed_status = None
        self.blocked_pages = []

    async def handle(self, route) -> None:
        request = route.request
        origin = request_origin(request.url)
        registered = origin in self.origins
        if self.sealed and not registered and origin not in self.seen:
            await route.abort()
            return
        self.seen.add(origin)
        if request.is_navigation_request() and _is_top_level(request):
            if not registered:
                self.blocked_pages.append(origin)
                await route.abort()
                return
        if request.method.upper() not in READ_METHODS:
            if registered and is_login_request(request):
                await route.continue_()
                return
            if not (self._permitted and registered):
                # Pengiriman ke pihak lain (mis. analitik) ditahan tanpa dihitung
                if registered:
                    self.blocked_writes += 1
                # "aborted": halaman tetap di tempatnya, tidak berganti ke halaman galat
                await route.abort("aborted")
                return
            self.writes += 1
        await route.continue_()

    def started(self, request) -> None:
        self.active.add(request)

    def ended(self, request) -> None:
        self.active.discard(request)

    def writing(self) -> bool:
        return any(r.method.upper() not in READ_METHODS for r in self.active)

    def saw_response(self, response) -> None:
        if (
            response.request.method.upper() not in READ_METHODS
            and response.status >= 400
            and request_origin(response.url) in self.origins
        ):
            self.failed_status = response.status

    def is_dev_socket(self, url: str) -> bool:
        """Hanya di luar produksi, ke aplikasi terdaftar di komputer ini sendiri."""
        parts = urlsplit(url)
        return (
            settings.APP_ENV != "production"
            and request_origin(url) in self.origins
            and parts.hostname in LOOPBACK_HOSTS
            and parts.path in DEV_SOCKET_PATHS
        )

    async def handle_socket(self, socket_route) -> None:
        # WebSocket bisa mengubah data tanpa terlihat penjaga; belum didukung
        if not self.is_dev_socket(socket_route.url):
            await socket_route.close()
            return
        socket_route.connect_to_server()
        # Satu arah: pesan dari halaman dibuang, tidak diteruskan ke aplikasi
        socket_route.on_message(lambda _: None)
