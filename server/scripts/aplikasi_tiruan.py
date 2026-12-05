"""
Aplikasi web tiruan untuk menguji kerja di aplikasi luar. Semua datanya di memori.

    python -m scripts.aplikasi_tiruan                 # http://127.0.0.1:8765/masuk
    python -m scripts.aplikasi_tiruan --kode sms      # minta kode SMS sesudah masuk
    python -m scripts.aplikasi_tiruan --satu-halaman  # formulir dikirim skrip, server lambat

Akun uji ada di `USERNAME` dan `PASSWORD` di bawah; nilai itu hanya berlaku di aplikasi ini.
"""

import argparse
import html
import json
import secrets
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from app.core.totp import TotpKey

USERNAME = "operator.uji"
PASSWORD = "sandi-aplikasi-uji"
# Kunci authenticator contoh dan kode "SMS" tetap, hanya untuk aplikasi tiruan
TOTP_SECRET = "JBSWY3DPEHPK3PXP"
SMS_CODE = "246810"


# Seluruhnya fiktif; dua nama sengaja mirip
EMPLOYEES = (
    ("1", "Andi Contoh", "10001", "Bagian Umum"),
    ("2", "Andi Contohan", "10002", "Bagian Keuangan"),
    ("3", "Budi Teladan", "10003", "Bagian Perencanaan"),
)


class MockApp:
    """Perilakunya bisa diubah lewat atribut selagi berjalan."""

    def __init__(self, port: int = 0, host: str = "127.0.0.1"):
        # "", "totp", atau "sms"
        self.second_step = ""
        self.captcha = False
        # Badge reCAPTCHA v3: hanya menilai di latar, tidak meminta apa pun
        self.captcha_badge = False
        # Halaman depan seperti ASN Digital: tombol Login (div biasa) baru tampil saat kursor
        # berada di atas bagian utama, dan ada tautan ke situs lain
        self.hover_gate = False
        # Seperti layar pemuat ASN Digital: menu hover baru aktif sesudah sekian milidetik
        self.hover_delay_ms = 0
        # grant_type permintaan token SSO yang sampai (halaman /sso)
        self.token_grants: list[str] = []
        # Isi perpanjangan sesi aplikasi yang sampai (PUT /api/refresh)
        self.refreshes: list[str] = []
        self.reject = False
        # Tombol biasa yang diam-diam mengirim data
        self.hidden_write = False
        # Formulir dikirim skrip tanpa memuat ulang halaman, dan server menjawab lambat
        self.single_page = False
        self.delay = 1.5
        self.password = PASSWORD
        self.reports: list[dict] = []
        self.deleted: list[str] = []
        self.drafts = 0
        self.login_attempts = 0
        # Semua permintaan yang benar-benar sampai
        self.requests = 0
        self.sessions: dict[str, bool] = {}
        handler = type("Handler", (_Handler,), {"app": self})
        self.server = ThreadingHTTPServer((host, port), handler)
        self.server.daemon_threads = True

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def __enter__(self) -> "MockApp":
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        return self

    def __exit__(self, *_) -> None:
        self.server.shutdown()
        self.server.server_close()


SINGLE_PAGE_SCRIPT = """<script>
document.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.target;
  const body = new URLSearchParams(new FormData(form));
  const answer = await fetch(form.action, { method: "POST", body });
  const page = new DOMParser().parseFromString(await answer.text(), "text/html");
  history.pushState({}, "", answer.url);
  document.title = page.title;
  document.body.innerHTML = page.body.innerHTML;
});
</script>"""


def _page(title: str, body: str) -> str:
    return (
        '<!doctype html><html lang="id"><head><meta charset="utf-8">'
        f"<title>{title} · Aplikasi Tiruan</title><style>"
        "body{font-family:sans-serif;max-width:640px;margin:32px auto;padding:0 16px}"
        "label{display:block;margin:12px 0 4px}input,textarea,select{padding:8px;width:100%}"
        "input[type=checkbox]{width:auto}button{margin-top:16px;padding:8px 16px}"
        "td,th{border:1px solid #ccc;padding:6px}table{border-collapse:collapse;width:100%}"
        f"</style></head><body><h1>{title}</h1>{body}</body></html>"
    )


class _Handler(BaseHTTPRequestHandler):
    app: MockApp

    def log_message(self, *_) -> None:
        pass

    def _send(self, body: str, status: int = 200) -> None:
        if self.app.single_page:
            body = body.replace("<body>", f"<body>{SINGLE_PAGE_SCRIPT}", 1)
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _attach(self, name: str, media: str, data: bytes) -> None:
        self.send_response(200)
        self.send_header("Content-Type", media)
        self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _go(self, path: str, cookie: str | None = None) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", path)
        if cookie:
            self.send_header("Set-Cookie", f"sesi={cookie}; Path=/; HttpOnly; Max-Age=3600")
        self.send_header("Content-Length", "0")
        self.end_headers()

    def _token(self) -> str:
        for part in self.headers.get("Cookie", "").split(";"):
            name, _, value = part.strip().partition("=")
            if name == "sesi":
                return value
        return ""

    def _form(self) -> dict[str, str]:
        size = int(self.headers.get("Content-Length") or 0)
        return {k: v[0] for k, v in parse_qs(self.rfile.read(size).decode()).items()}

    def _hover_landing(self) -> str:
        return _page(
            "Beranda Publik",
            """<style>.tombol{opacity:0;display:inline-block;padding:24px}
            .siap .utama:hover .tombol{opacity:1;cursor:pointer}</style>
            <div class="utama"><p>Selamat datang di aplikasi tiruan</p>
            <div class="tombol" id="lg"><span>Login</span></div></div>
            <a href="http://majalah.invalid/edisi">Majalah Digital</a>
            <script>document.getElementById("lg").addEventListener("click",
              () => { location.href = "/masuk?form=1"; });
            setTimeout(() => document.body.classList.add("siap"), """
            + str(int(self.app.hover_delay_ms))
            + ");</script>",
        )

    def _login_page(self, error: str = "") -> str:
        alert = f'<p role="alert">{error}</p>' if error else ""
        captcha = (
            '<div class="g-recaptcha" style="width:300px;height:70px">Saya bukan robot</div>'
            if self.app.captcha
            else ""
        )
        if self.app.captcha_badge:
            captcha += (
                '<div class="grecaptcha-badge" style="width:256px;height:60px">'
                '<div class="grecaptcha-logo"><iframe title="reCAPTCHA" style="width:256px;'
                'height:60px" src="about:blank?k=uji&amp;size=invisible"></iframe></div></div>'
            )
        return _page(
            "Masuk",
            f"""{alert}<form method="post" action="/masuk">
            <label for="username">Username</label><input id="username" name="username">
            <label for="password">Password</label>
            <input id="password" name="password" type="password">
            {captcha}<button type="submit">Masuk</button></form>""",
        )

    def _code_page(self, error: str = "") -> str:
        alert = f'<p role="alert">{error}</p>' if error else ""
        source = "aplikasi authenticator" if self.app.second_step == "totp" else "SMS"
        return _page(
            "Verifikasi",
            f"""{alert}<p>Masukkan kode dari {source}.</p><form method="post" action="/kode">
            <label for="kode">Kode verifikasi</label>
            <input id="kode" name="kode" inputmode="numeric">
            <button type="submit">Verifikasi</button></form>""",
        )

    def do_GET(self) -> None:
        self.app.requests += 1
        path = urlsplit(self.path).path
        state = self.app.sessions.get(self._token())
        if path in ("/", "/masuk"):
            if state:
                return self._go("/beranda")
            if self.app.hover_gate and "form" not in urlsplit(self.path).query:
                return self._send(self._hover_landing())
            return self._send(self._login_page())
        if path == "/kode":
            return self._send(self._code_page())
        if path == "/sso":
            # Seperti ASN Digital: token SSO diperpanjang, lalu sesi aplikasi diperbarui lewat
            # PUT /api/refresh; halaman baru tampil sesudah keduanya berhasil
            query = parse_qs(urlsplit(self.path).query)
            grant = query.get("grant", ["refresh_token"])[0]
            refresh = query.get("refresh", [None])[0]
            return self._send(
                _page(
                    "Aplikasi SSO",
                    '<p id="isi">Memuat...</p><script>'
                    f"const refresh = {html.escape(json.dumps(refresh), quote=False)};"
                    'const isi = t => { document.getElementById("isi").textContent = t; };'
                    'fetch("/realms/uji/protocol/openid-connect/token", {method: "POST", '
                    'headers: {"Content-Type": "application/x-www-form-urlencoded"}, '
                    f'body: "grant_type={html.escape(grant)}"}})'
                    ".then(r => { if (!r.ok) return; if (refresh === null) return isi("
                    '"Halaman siap"); return fetch("/api/refresh", {method: "PUT", headers: '
                    '{"Content-Type": "application/json"}, body: refresh}).then(x => isi('
                    'x.ok ? "Halaman siap" : "Anda dikeluarkan")); })'
                    '.catch(() => isi("Anda dikeluarkan"));</script>',
                )
            )
        if not state:
            return self._go("/masuk")
        if path == "/beranda":
            return self._send(
                _page(
                    "Beranda",
                    '<p>Selamat datang.</p><a href="/laporan">Laporan Harian</a> '
                    '<a href="/pegawai">Data Pegawai</a>',
                )
            )
        if path == "/pegawai":
            query = parse_qs(urlsplit(self.path).query).get("cari", [""])[0]
            return self._send(self._employee_list(query))
        for key, name, number, unit in EMPLOYEES:
            if path == f"/pegawai/{key}/unduh":
                rows = f"Nama,Nomor pegawai,Unit\n{name},{number},{unit}\n"
                return self._attach(f"profil-{number}.csv", "text/csv", rows.encode())
            if path == f"/pegawai/{key}/lembar":
                return self._send(
                    _page("Lembar Profil", f"<p>Nama: {name}</p><p>Nomor: {number}</p>")
                )
        found = next((e for e in EMPLOYEES if path == f"/pegawai/{e[0]}"), None)
        if found:
            return self._send(self._employee_page(*found))
        if path == "/laporan":
            return self._send(self._list_page())
        if path == "/laporan/baru":
            return self._send(self._new_page())
        if path == "/laporan/selesai":
            number = f"LH-{len(self.app.reports):03d}"
            return self._send(
                _page(
                    "Terkirim",
                    f'<p role="status">Laporan terkirim. Nomor bukti {number}</p>'
                    '<a href="/laporan">Kembali ke daftar</a>',
                )
            )
        self._send(_page("Tidak ada", ""), 404)

    def _employee_list(self, query: str) -> str:
        rows = "".join(
            f'<tr><td><a href="/pegawai/{key}">Lihat profil {name}</a></td><td>{number}</td></tr>'
            for key, name, number, _ in EMPLOYEES
            if query.lower() in name.lower()
        )
        empty = "<tr><td colspan=2>Pegawai tidak ditemukan.</td></tr>"
        return _page(
            "Data Pegawai",
            '<form method="get" action="/pegawai"><label for="cari">Cari nama pegawai</label>'
            f'<input id="cari" name="cari" value="{html.escape(query)}">'
            '<button type="submit">Cari</button></form>'
            f"<table><tr><th>Nama</th><th>Nomor</th></tr>{rows or empty}</table>",
        )

    def _employee_page(self, key: str, name: str, number: str, unit: str) -> str:
        draft = (
            "<button type=\"button\" onclick=\"fetch('/laporan/draf',{method:'POST'})\">"
            "Perbarui</button>"
            if self.app.hidden_write
            else ""
        )
        return _page(
            "Profil Pegawai",
            f"<dl><dt>Nama</dt><dd>{name}</dd><dt>Nomor pegawai</dt><dd>{number}</dd>"
            f"<dt>Unit</dt><dd>{unit}</dd><dt>Status</dt><dd>Aktif</dd></dl>"
            f'<form method="post" action="/laporan/{key}/hapus"><button>Hapus pegawai</button>'
            f'</form>{draft}<a href="/pegawai">Kembali ke daftar</a>'
            f' <a href="/pegawai/{key}/unduh">Unduh profil</a>'
            '<button type="button" onclick="window.print()">Cetak profil</button>'
            f'<button type="button" onclick="window.open(\'/pegawai/{key}/lembar\')">'
            "Buka lembar</button>",
        )

    def _list_page(self) -> str:
        rows = "".join(
            f"<tr><td>{html.escape(r['tanggal'])}</td><td>{html.escape(r['uraian'])}</td>"
            f'<td><form method="post" action="/laporan/{i}/hapus">'
            f"<button>Hapus laporan {i}</button></form></td></tr>"
            for i, r in enumerate(self.app.reports, start=1)
            if str(i) not in self.app.deleted
        )
        empty = "<tr><td colspan=3>Belum ada laporan.</td></tr>"
        return _page(
            "Laporan Harian",
            '<a href="/laporan/baru">Tambah laporan</a>'
            f"<table><tr><th>Tanggal</th><th>Uraian</th><th></th></tr>{rows or empty}</table>",
        )

    def _new_page(self) -> str:
        label, field, button = "Uraian kegiatan", "uraian", "Kirim laporan"
        extra = (
            "<button type=\"button\" onclick=\"fetch('/laporan/draf',{method:'POST'})\">"
            "Perbarui</button>"
            if self.app.hidden_write
            else ""
        )
        return _page(
            "Laporan Baru",
            f"""<form method="post" action="/laporan">
            <label for="tanggal">Tanggal</label><input id="tanggal" name="tanggal">
            <label for="{field}">{label}</label>
            <textarea id="{field}" name="{field}" required></textarea>
            <label for="jenis">Jenis</label>
            <select id="jenis" name="jenis"><option>Harian</option><option>Lembur</option></select>
            <label><input type="checkbox" name="benar"> Data sudah benar</label>
            {extra}<button type="submit">{button}</button></form>""",
        )

    def do_PUT(self) -> None:
        if urlsplit(self.path).path == "/api/refresh":
            size = int(self.headers.get("Content-Length") or 0)
            self.app.refreshes.append(self.rfile.read(size).decode())
            return self._send("{}")
        return self._send(_page("Tidak ada", ""), 404)

    def do_POST(self) -> None:
        path = urlsplit(self.path).path
        form = self._form()
        if self.app.single_page:
            time.sleep(self.app.delay)
        if path.endswith("/openid-connect/token"):
            self.app.token_grants.append(form.get("grant_type", ""))
            return self._send('{"access_token": "uji"}')
        if path == "/masuk":
            self.app.login_attempts += 1
            if form.get("username") != USERNAME or form.get("password") != self.app.password:
                return self._send(self._login_page("Username atau password salah."))
            token = secrets.token_hex(16)
            self.app.sessions[token] = not self.app.second_step
            return self._go("/kode" if self.app.second_step else "/beranda", token)
        token = self._token()
        if path == "/kode" and token in self.app.sessions:
            expected = {SMS_CODE}
            if self.app.second_step == "totp":
                key = TotpKey(TOTP_SECRET)
                expected = {key.code_at(time.time() + shift) for shift in (-30, 0, 30)}
            if form.get("kode", "").strip() not in expected:
                return self._send(self._code_page("Kode salah."))
            self.app.sessions[token] = True
            return self._go("/beranda")
        if not self.app.sessions.get(token):
            return self._go("/masuk")
        if path == "/laporan":
            if self.app.reject:
                return self._send(_page("Gagal", '<p role="alert">Ditolak.</p>'), 500)
            self.app.reports.append(
                {
                    "tanggal": form.get("tanggal", ""),
                    "uraian": form.get("uraian", ""),
                    "jenis": form.get("jenis", ""),
                }
            )
            return self._go("/laporan/selesai")
        if path == "/laporan/draf":
            self.app.drafts += 1
            return self._send("ok")
        if path.startswith("/laporan/") and path.endswith("/hapus"):
            self.app.deleted.append(path.split("/")[2])
            return self._go("/laporan")
        self._send(_page("Tidak ada", ""), 404)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--kode", choices=["totp", "sms"], default="")
    parser.add_argument("--captcha", action="store_true")
    parser.add_argument("--satu-halaman", action="store_true")
    options = parser.parse_args()
    app = MockApp(options.port)
    app.second_step = options.kode
    app.captcha = options.captcha
    app.single_page = options.satu_halaman
    print(f"Aplikasi tiruan di {app.url}/masuk (akun uji ada di berkas ini).")
    print("Tekan Ctrl+C untuk berhenti.")
    try:
        app.server.serve_forever()
    except KeyboardInterrupt:
        app.server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
