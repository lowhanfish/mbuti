"""
Aplikasi uji coba untuk tugas otomatis: buku kegiatan harian fiktif. Masuk dengan username,
password, dan kode authenticator; isi kegiatan per tanggal dengan kolom wajib; simpan; hapus.
Datanya disimpan di berkas JSON agar hasil kerja role bisa diperiksa sesudah putaran selesai.

    cd server && .venv/bin/python -m scripts.aplikasi_uji_kegiatan     # http://127.0.0.1:8766

Akun dan kunci authenticator di bawah hanya berlaku di aplikasi ini.
"""

import argparse
import datetime
import html
import json
import secrets
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit

from app.core.totp import TotpKey

USERNAME = "pegawai.uji"
PASSWORD = "sandi-kegiatan-uji"
TOTP_SECRET = "KRUGKIDROVUWG2ZA"
PORT = 8766
DATA = Path(__file__).resolve().parents[1] / "uploads" / "aplikasi_uji" / "kegiatan.json"
UNITS = ("Dokumen", "Kegiatan", "Laporan", "Berkas")
FIELDS = ("uraian", "jam_mulai", "jam_selesai", "realisasi", "satuan", "bukti")


class Store:
    """Kegiatan per tanggal di berkas JSON."""

    def __init__(self, path: Path):
        self.path, self.lock = path, threading.Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]")

    def all(self) -> list[dict]:
        with self.lock:
            return json.loads(self.path.read_text())

    def on(self, date: str) -> list[dict]:
        return sorted(
            (item for item in self.all() if item["tanggal"] == date), key=lambda i: i["jam_mulai"]
        )

    def add(self, item: dict) -> None:
        with self.lock:
            items = json.loads(self.path.read_text())
            items.append({**item, "id": secrets.token_hex(4), "dibuat": time.time()})
            self.path.write_text(json.dumps(items, ensure_ascii=False, indent=1))

    def remove(self, key: str) -> None:
        with self.lock:
            items = [i for i in json.loads(self.path.read_text()) if i["id"] != key]
            self.path.write_text(json.dumps(items, ensure_ascii=False, indent=1))


def problems(form: dict[str, str]) -> dict[str, str]:
    """Galat per kolom, seperti validasi di sisi server aplikasi sungguhan."""
    found = {name: "Wajib diisi." for name in FIELDS if not form.get(name, "").strip()}
    start, end = form.get("jam_mulai", ""), form.get("jam_selesai", "")
    if start and end and end <= start:
        found["jam_selesai"] = "Jam selesai harus sesudah jam mulai."
    amount = form.get("realisasi", "")
    if amount and not (amount.isdigit() and int(amount) > 0):
        found["realisasi"] = "Diisi bilangan bulat positif."
    if form.get("satuan") and form["satuan"] not in UNITS:
        found["satuan"] = "Pilih salah satu satuan."
    link = form.get("bukti", "")
    if link and not link.startswith(("http://", "https://")):
        found["bukti"] = "Tautan harus diawali http:// atau https://."
    return found


def minutes(item: dict) -> int:
    def at(text: str) -> int:
        hour, minute = text.split(":")
        return int(hour) * 60 + int(minute)

    return at(item["jam_selesai"]) - at(item["jam_mulai"])


def _page(title: str, body: str) -> str:
    return (
        '<!doctype html><html lang="id"><head><meta charset="utf-8">'
        f"<title>{title} · Buku Kegiatan Uji</title><style>"
        "body{font-family:sans-serif;max-width:720px;margin:32px auto;padding:0 16px}"
        "label{display:block;margin:12px 0 4px}input,select{padding:8px;width:100%}"
        "button{margin-top:16px;padding:8px 16px}.galat{color:#b00020}"
        "[role=status]{background:#e7f6ea;padding:8px}"
        "td,th{border:1px solid #ccc;padding:6px}table{border-collapse:collapse;width:100%}"
        f"</style></head><body><h1>{title}</h1>{body}</body></html>"
    )


class _Handler(BaseHTTPRequestHandler):
    app: "TestApp"

    def log_message(self, *_) -> None:
        pass

    def _send(self, body: str, status: int = 200) -> None:
        data = body.encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _go(self, path: str, cookie: str | None = None) -> None:
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", path)
        if cookie:
            self.send_header("Set-Cookie", f"sesi={cookie}; Path=/; HttpOnly; Max-Age=28800")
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

    def _login_page(self, error: str = "") -> str:
        note = f'<p class="galat" role="alert">{error}</p>' if error else ""
        return _page(
            "Masuk",
            f"""{note}<form method="post" action="/masuk">
            <label for="u">Nama pengguna</label>
            <input id="u" name="username" autocomplete="username">
            <label for="p">Kata sandi</label><input id="p" name="password" type="password"
            autocomplete="current-password"><button>Masuk</button></form>""",
        )

    def _code_page(self, error: str = "") -> str:
        note = f'<p class="galat" role="alert">{error}</p>' if error else ""
        return _page(
            "Kode Authenticator",
            f"""{note}<form method="post" action="/kode">
            <label for="k">Kode 6 angka dari aplikasi authenticator</label>
            <input id="k" name="kode" inputmode="numeric" autocomplete="one-time-code">
            <button>Verifikasi</button></form>""",
        )

    def _day(self, date: str, form: dict | None = None, errors: dict | None = None) -> str:
        form, errors = form or {}, errors or {}
        day = datetime.date.fromisoformat(date)
        prev, nxt = day - datetime.timedelta(days=1), day + datetime.timedelta(days=1)
        items = self.app.store.on(date)
        total = sum(minutes(i) for i in items)
        rows = "".join(
            f"<tr><td>{html.escape(i['jam_mulai'])}–{html.escape(i['jam_selesai'])}</td>"
            f"<td>{html.escape(i['uraian'])}</td><td>{html.escape(i['realisasi'])} "
            f'{html.escape(i["satuan"])}</td><td><a href="{html.escape(i["bukti"])}">bukti</a></td>'
            f'<td><form method="post" action="/hapus"><input type="hidden" name="id" '
            f'value="{i["id"]}"><input type="hidden" name="tanggal" value="{date}">'
            "<button>Hapus</button></form></td></tr>"
            for i in items
        )
        table = (
            "<table><tr><th>Jam</th><th>Uraian</th><th>Realisasi</th><th>Bukti</th><th></th></tr>"
            f"{rows}</table>"
            if items
            else "<p>Belum ada kegiatan pada tanggal ini.</p>"
        )
        saved = ""
        if self.path.endswith("&tersimpan=1"):
            saved = '<p role="status">Kegiatan tersimpan.</p>'

        def field(name: str, label: str, control: str) -> str:
            error = errors.get(name, "")
            note = f'<span class="galat" id="g-{name}">{error}</span>' if error else ""
            return f'<label for="{name}">{label}</label>{control}{note}'

        def value(name: str) -> str:
            return html.escape(form.get(name, ""), quote=True)

        def entry(name: str, extra: str = "") -> str:
            return f'<input id="{name}" name="{name}" {extra} value="{value(name)}">'

        options = "".join(
            f"<option{' selected' if form.get('satuan') == u else ''}>{u}</option>" for u in UNITS
        )
        choice = (
            '<select id="satuan" name="satuan"><option value="">Pilih satuan</option>'
            f"{options}</select>"
        )
        alert = (
            '<p class="galat" role="alert">Kegiatan belum disimpan. '
            "Periksa kolom yang ditandai.</p>"
            if errors
            else ""
        )
        return _page(
            f"Kegiatan {day.strftime('%d-%m-%Y')}",
            f"""<p><a href="/hari?tanggal={prev}">‹ Hari sebelumnya</a> ·
            <a href="/hari?tanggal={nxt}">Hari berikutnya ›</a> · <a href="/keluar">Keluar</a></p>
            {saved}<h2>Daftar kegiatan (total {total // 60} jam {total % 60} menit)</h2>{table}
            <h2>Tambah kegiatan</h2>{alert}
            <form method="post" action="/simpan" novalidate>
            <input type="hidden" name="tanggal" value="{date}">
            {field("uraian", "Uraian kegiatan", entry("uraian"))}
            {field("jam_mulai", "Jam mulai", entry("jam_mulai", 'type="time"'))}
            {field("jam_selesai", "Jam selesai", entry("jam_selesai", 'type="time"'))}
            {field("realisasi", "Realisasi (jumlah)", entry("realisasi", 'inputmode="numeric"'))}
            {field("satuan", "Satuan", choice)}
            {field("bukti", "Tautan bukti dukung", entry("bukti"))}
            <button>Simpan</button></form>""",
        )

    def _signed_in(self) -> bool:
        return self._token() in self.app.sessions

    def do_GET(self) -> None:
        parts = urlsplit(self.path)
        query = parse_qs(parts.query)
        if parts.path in ("/", "/masuk"):
            return self._send(self._login_page())
        if parts.path == "/kode":
            if self._token() not in self.app.waiting:
                return self._go("/masuk")
            return self._send(self._code_page())
        if parts.path == "/keluar":
            self.app.sessions.discard(self._token())
            return self._go("/masuk")
        if not self._signed_in():
            return self._go("/masuk")
        if parts.path == "/hari":
            date = (query.get("tanggal") or [datetime.date.today().isoformat()])[0]
            try:
                datetime.date.fromisoformat(date)
            except ValueError:
                return self._send(_page("Tanggal salah", "<p>Tanggal tidak dikenal.</p>"), 400)
            return self._send(self._day(date))
        return self._send(_page("Tidak ditemukan", "<p>Halaman tidak ada.</p>"), 404)

    def do_POST(self) -> None:
        path, form = urlsplit(self.path).path, self._form()
        if path == "/masuk":
            if form.get("username") != USERNAME or form.get("password") != PASSWORD:
                return self._send(self._login_page("Nama pengguna atau kata sandi salah."))
            token = secrets.token_hex(16)
            self.app.waiting.add(token)
            return self._go("/kode", token)
        if path == "/kode":
            token = self._token()
            if token not in self.app.waiting:
                return self._go("/masuk")
            key = TotpKey(TOTP_SECRET)
            now = time.time()
            valid = {key.code_at(now + shift) for shift in (-30, 0, 30)}
            if form.get("kode", "").strip() not in valid:
                return self._send(self._code_page("Kode salah atau kedaluwarsa."))
            self.app.waiting.discard(token)
            self.app.sessions.add(token)
            return self._go(f"/hari?tanggal={datetime.date.today().isoformat()}")
        if not self._signed_in():
            return self._go("/masuk")
        date = form.get("tanggal", "")
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            return self._send(_page("Tanggal salah", "<p>Tanggal tidak dikenal.</p>"), 400)
        if path == "/simpan":
            errors = problems(form)
            if errors:
                return self._send(self._day(date, form, errors), HTTPStatus.UNPROCESSABLE_ENTITY)
            self.app.store.add({"tanggal": date, **{k: form[k].strip() for k in FIELDS}})
            return self._go("/hari?" + urlencode({"tanggal": date}) + "&tersimpan=1")
        if path == "/hapus":
            self.app.store.remove(form.get("id", ""))
            return self._go("/hari?" + urlencode({"tanggal": date}))
        return self._send(_page("Tidak ditemukan", "<p>Halaman tidak ada.</p>"), 404)


class TestApp:
    """Bisa dijalankan di utas untuk pengujian (`with TestApp(port=0, data=...)`)."""

    __test__ = False

    def __init__(self, port: int = PORT, host: str = "127.0.0.1", data: Path = DATA):
        self.store = Store(data)
        self.sessions: set[str] = set()
        self.waiting: set[str] = set()
        handler = type("Handler", (_Handler,), {"app": self})
        self.server = ThreadingHTTPServer((host, port), handler)
        self.thread: threading.Thread | None = None

    @property
    def url(self) -> str:
        host, port = self.server.server_address[:2]
        return f"http://{host}:{port}"

    def __enter__(self) -> "TestApp":
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        return self

    def __exit__(self, *_) -> None:
        self.server.shutdown()
        self.server.server_close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--port", type=int, default=PORT)
    parser.add_argument("--data", type=Path, default=DATA)
    args = parser.parse_args()
    app = TestApp(port=args.port, data=args.data)
    print(f"Buku Kegiatan Uji berjalan di {app.url}/masuk (data: {args.data})")
    try:
        app.server.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
