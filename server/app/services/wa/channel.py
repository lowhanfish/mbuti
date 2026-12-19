"""
Kanal WhatsApp yang bisa diganti: tiruan (uji), tidak resmi (layanan Baileys), dan resmi (Cloud
API Meta).

Hanya tiga hal yang diminta dari kanal: mengirim teks, memastikan kiriman masuk memang dari kanal
itu,
dan membaca kiriman masuk menjadi bentuk yang sama. Kode persetujuan, audit, dan aturan ambigu ada
di
modul lain dan tidak tahu kanal mana yang dipakai.
"""

import base64
import hashlib
import hmac
import logging
import uuid
from collections.abc import Mapping
from dataclasses import dataclass
from functools import lru_cache
from typing import Protocol

import httpx

from app.core.config import settings
from app.services.wa.phone import InvalidPhone, normalize

logger = logging.getLogger("mbuti.wa")


class ChannelError(RuntimeError):
    """Pesan tidak terkirim; layak dicoba lagi nanti."""


@dataclass
class Inbound:
    phone: str
    text: str
    provider_ref: str
    # ID pesan yang dibalas (fitur reply), bila ada
    reply_to_ref: str | None = None
    # image, atau lampiran yang tidak bisa dibaca: too_large, failed, other
    media: str = ""
    image: bytes | None = None
    # Hanya berkas skill (.md)
    document: str = ""
    file_name: str = ""


@dataclass
class GatewayStatus:
    connected: bool
    qr: str | None
    phone: str | None


class Channel(Protocol):
    name: str
    # Bisa mengirim berkas (hasil yang diminta pemilik lewat WhatsApp)
    files: bool

    async def send(self, phone: str, text: str) -> str:
        """Mengirim teks; mengembalikan ID pesan dari kanal."""

    async def send_file(
        self, phone: str, data: bytes, file_name: str, media: str, caption: str
    ) -> str:
        """Mengirim satu berkas dengan keterangannya; mengembalikan ID pesan dari kanal."""

    async def typing(self, phone: str, ref: str | None) -> None:
        """Tanda dibaca dan "sedang mengetik" untuk pesan pemilik. Tidak pernah gagal keras."""

    def authentic(self, body: bytes, headers: Mapping[str, str]) -> bool:
        """Kiriman masuk (webhook) benar dari kanal ini."""

    def parse(self, payload: dict) -> list[Inbound]:
        """Isi kiriman masuk menjadi pesan seragam."""


def _same(a: str, b: str) -> bool:
    return bool(a) and hmac.compare_digest(a.encode(), b.encode())


def _lower(headers: Mapping[str, str]) -> dict[str, str]:
    return {k.lower(): v for k, v in headers.items()}


def _clean(raw: str) -> str | None:
    try:
        return normalize(raw)
    except InvalidPhone:
        return None


class MockChannel:
    """Tidak ke mana-mana: pesan keluar hanya tercatat; pesan masuk disimulasikan lewat API."""

    name = "mock"
    files = True

    async def send(self, phone: str, text: str) -> str:
        return f"mock-{uuid.uuid4().hex[:16]}"

    async def send_file(
        self, phone: str, data: bytes, file_name: str, media: str, caption: str
    ) -> str:
        return f"mock-{uuid.uuid4().hex[:16]}"

    async def typing(self, phone: str, ref: str | None) -> None:
        return None

    def authentic(self, body: bytes, headers: Mapping[str, str]) -> bool:
        # Kanal tiruan tidak punya webhook luar; masuknya lewat rute admin yang terautentikasi
        return False

    def parse(self, payload: dict) -> list[Inbound]:
        return [
            Inbound(
                phone,
                str(m.get("text", "")),
                str(m.get("id") or uuid.uuid4().hex),
                m.get("reply_to"),
            )
            for m in payload.get("messages", [])
            if (phone := _clean(str(m.get("from", ""))))
        ]


class GatewayChannel:
    """
    WhatsApp tidak resmi lewat layanan kecil terpisah (`whatsapp-gateway/`, pustaka Baileys).
    Layanan itu
    memegang sesi tertaut (QR); backend hanya berbicara HTTP dengannya.
    """

    name = "unofficial"
    files = True

    def __init__(self, client: httpx.AsyncClient | None = None):
        self._client = client

    def _secret(self) -> str:
        return settings.WA_GATEWAY_SECRET.get_secret_value()

    async def send(self, phone: str, text: str) -> str:
        try:
            async with self._http() as client:
                response = await client.post(
                    f"{settings.WA_GATEWAY_URL.rstrip('/')}/kirim",
                    json={"to": phone, "text": text},
                    headers={"X-Gateway-Secret": self._secret()},
                )
            response.raise_for_status()
            return str(response.json().get("id") or uuid.uuid4().hex)
        except (httpx.HTTPError, ValueError) as exc:
            raise ChannelError(
                f"Layanan WhatsApp tidak bisa dihubungi: {type(exc).__name__}"
            ) from exc

    async def send_file(
        self, phone: str, data: bytes, file_name: str, media: str, caption: str
    ) -> str:
        try:
            async with self._http() as client:
                response = await client.post(
                    f"{settings.WA_GATEWAY_URL.rstrip('/')}/kirim-berkas",
                    json={
                        "to": phone,
                        "data": base64.b64encode(data).decode(),
                        "fileName": file_name,
                        "mimetype": media,
                        "caption": caption,
                    },
                    headers={"X-Gateway-Secret": self._secret()},
                    timeout=60,
                )
            response.raise_for_status()
            return str(response.json().get("id") or uuid.uuid4().hex)
        except (httpx.HTTPError, ValueError) as exc:
            raise ChannelError(
                f"Layanan WhatsApp tidak bisa dihubungi: {type(exc).__name__}"
            ) from exc

    async def typing(self, phone: str, ref: str | None) -> None:
        # Hanya hiasan: gagal atau lambat tidak boleh menahan balasan
        try:
            async with self._http() as client:
                await client.post(
                    f"{settings.WA_GATEWAY_URL.rstrip('/')}/mengetik",
                    json={"to": phone, "id": ref},
                    headers={"X-Gateway-Secret": self._secret()},
                    timeout=3,
                )
        except httpx.HTTPError as exc:
            logger.info("Tanda mengetik tidak terkirim: %s", type(exc).__name__)

    async def status(self) -> GatewayStatus:
        """Keadaan sesi tertaut di layanan; QR terisi selama menunggu dipindai."""
        try:
            async with self._http() as client:
                response = await client.get(
                    f"{settings.WA_GATEWAY_URL.rstrip('/')}/status",
                    headers={"X-Gateway-Secret": self._secret()},
                    timeout=5,
                )
            response.raise_for_status()
            data = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise ChannelError(
                f"Layanan WhatsApp tidak bisa dihubungi: {type(exc).__name__}"
            ) from exc
        phone = _clean(str(data.get("phone") or ""))
        return GatewayStatus(
            connected=bool(data.get("connected")), qr=data.get("qr") or None, phone=phone
        )

    def _http(self):
        if self._client is not None:
            return _Borrowed(self._client)
        return httpx.AsyncClient(timeout=20)

    def authentic(self, body: bytes, headers: Mapping[str, str]) -> bool:
        return _same(self._secret(), _lower(headers).get("x-gateway-secret", ""))

    def parse(self, payload: dict) -> list[Inbound]:
        phone = _clean(str(payload.get("from", "")))
        media = payload.get("media") if isinstance(payload.get("media"), dict) else {}
        kind, image = str(media.get("kind") or ""), None
        if kind == "image":
            try:
                image = base64.b64decode(str(media.get("data") or ""), validate=True)
            except ValueError:
                kind = "failed"
        document, file_name = "", str(media.get("name") or "")[:160]
        if kind == "document":
            try:
                data = base64.b64decode(str(media.get("data") or ""), validate=True)
                document = data.decode("utf-8")
            except ValueError:
                kind = "failed"
        if not phone or not (payload.get("text") or kind):
            return []
        return [
            Inbound(
                phone,
                str(payload.get("text") or ""),
                str(payload.get("id") or uuid.uuid4().hex),
                payload.get("replyTo") or None,
                media=kind,
                image=image,
                document=document,
                file_name=file_name,
            )
        ]


class CloudChannel:
    """WhatsApp Business Platform (Cloud API), disiapkan lewat konfigurasi; belum ke akun nyata."""

    name = "official"
    # Berkas lewat Cloud API butuh unggah media lebih dulu; belum dibuat
    files = False

    def __init__(self, client: httpx.AsyncClient | None = None):
        self._client = client

    async def send_file(
        self, phone: str, data: bytes, file_name: str, media: str, caption: str
    ) -> str:
        raise ChannelError("Pengiriman berkas belum tersedia pada WhatsApp resmi.")

    async def typing(self, phone: str, ref: str | None) -> None:
        # Belum dipasang pada WhatsApp resmi
        return None

    async def send(self, phone: str, text: str) -> str:
        if not settings.WA_CLOUD_PHONE_NUMBER_ID or not settings.WA_CLOUD_TOKEN.get_secret_value():
            raise ChannelError("WhatsApp resmi belum dikonfigurasi.")
        url = (
            f"https://graph.facebook.com/{settings.WA_CLOUD_API_VERSION}/"
            f"{settings.WA_CLOUD_PHONE_NUMBER_ID}/messages"
        )
        try:
            async with (
                _Borrowed(self._client) if self._client else httpx.AsyncClient(timeout=20)
            ) as client:
                response = await client.post(
                    url,
                    json={
                        "messaging_product": "whatsapp",
                        "to": phone,
                        "type": "text",
                        "text": {"body": text, "preview_url": False},
                    },
                    headers={
                        "Authorization": f"Bearer {settings.WA_CLOUD_TOKEN.get_secret_value()}"
                    },
                )
            response.raise_for_status()
            return str(response.json()["messages"][0]["id"])
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as exc:
            raise ChannelError(f"WhatsApp resmi menolak kiriman: {type(exc).__name__}") from exc

    def authentic(self, body: bytes, headers: Mapping[str, str]) -> bool:
        secret = settings.WA_CLOUD_APP_SECRET.get_secret_value()
        if not secret:
            return False
        expected = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        return _same(expected, _lower(headers).get("x-hub-signature-256", ""))

    def parse(self, payload: dict) -> list[Inbound]:
        found: list[Inbound] = []
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                for message in change.get("value", {}).get("messages", []):
                    phone = _clean(str(message.get("from", "")))
                    body = (message.get("text") or {}).get("body")
                    if phone and body:
                        found.append(
                            Inbound(
                                phone,
                                body,
                                str(message.get("id", "")),
                                (message.get("context") or {}).get("id"),
                            )
                        )
        return found


class _Borrowed:
    """Klien milik pemanggil (uji) dipakai tanpa ditutup."""

    def __init__(self, client: httpx.AsyncClient):
        self._client = client

    async def __aenter__(self) -> httpx.AsyncClient:
        return self._client

    async def __aexit__(self, *exc) -> None:
        return None


CHANNELS = {"mock": MockChannel, "unofficial": GatewayChannel, "official": CloudChannel}


@lru_cache
def get_channel() -> Channel:
    return CHANNELS[settings.WA_CHANNEL]()
