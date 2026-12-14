"""
Satu sesi peramban untuk satu putaran, beserta tindakan yang menyentuh rahasia.

Pesan galat Playwright memuat nilai yang sedang diisikan, jadi tidak pernah dicatat atau
diteruskan; hanya jenisnya.
"""

import asyncio
import contextlib
import difflib
import io
import json
import logging
import os
import re
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol
from urllib.parse import urlsplit

from PIL import Image
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from app.core.config import settings
from app.services.browser.files import MAX_BYTES, Received
from app.services.browser.network import AddressProxy, RequestGate, request_origin
from app.services.browser.risk import click_risk, is_card_field
from app.services.vault.secrets import Credentials

logger = logging.getLogger("mbuti.browser")

# Peramban di dalam folder proyek bila ada, supaya tidak ikut terhapus pembersih cache
BROWSERS = Path(__file__).resolve().parents[3] / ".peramban"
if BROWSERS.is_dir():
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", str(BROWSERS))

PAGE_SCRIPT = (Path(__file__).parent / "page.js").read_text(encoding="utf-8")
VIEWPORT = {"width": 1280, "height": 800}
SHOT_WIDTH = 1280
MAX_LOGIN_FAILURES = 2
# Batas menunggu klik pertama; cukup untuk mengetahui ada jendela yang menghalangi
COVER_CHECK_MS = 3000
COVERED = (
    "Elemen tertutup jendela lain yang sedang terbuka. Tutup dulu jendela itu "
    "(mis. tombol Tutup atau ×), lalu coba lagi."
)
# Jaringan dianggap tenang bila selama ini tidak ada permintaan berjalan
QUIET_SECONDS = 0.3
# Batas menunggu permintaan baca (aplikasi yang terus bertanya ke server tidak pernah tenang)
READ_WAIT_SECONDS = 8
# Halaman yang belum berisi apa pun (aplikasi lambat) ditunggu selama ini, lalu dibuka ulang sekali
BLANK_WAIT_SECONDS = 20
# Membuka alamat cukup sampai halamannya bisa dipakai (bukan semua gambar dan huruf termuat),
# dengan batas yang longgar untuk situs pemerintah yang lambat
OPEN_TIMEOUT_MS = 60_000
BLANK_TEXT = 200
# Lama menunggu kolom masuk menghilang sesudah tombolnya ditekan
LOGIN_GONE_MS = 3000
HIDDEN = "‹rahasia›"
# Dialog cetak tidak ada di peramban tanpa jendela: halaman hanya ditandai, lalu dicetak ke PDF
PRINT_HOOK = "window.print = () => document.documentElement.setAttribute('data-mbuti-print', '1')"
PRINT_MARK = "data-mbuti-print"
# Jeda agar unduhan yang dipicu klik sempat muncul
DOWNLOAD_GRACE_SECONDS = 0.5
BROWSER_ENV = ("HOME", "PATH", "TMPDIR", "LANG", "TZ")
# Jeda sebelum membuka aplikasi lagi sesudah gagal; gangguan jaringan sering lewat sendiri
GOTO_WAITS = (3, 8)
# Hanya kode galat jaringan yang dicatat, bukan seluruh pesan Playwright
NET_ERROR = re.compile(r"net::ERR_[A-Z_]+|Timeout \d+ms exceeded")

CAPTCHA = (
    "Aplikasi menampilkan CAPTCHA. Putaran dihentikan karena MBUTI tidak melewati CAPTCHA; "
    "selesaikan pekerjaan ini langsung di aplikasinya."
)
PAYMENT = "Pembayaran dan transfer tidak didukung. Putaran dihentikan."
OUTSIDE = "Halaman di luar alamat yang terdaftar di brankas tidak dibuka."
# Tanda kode dikirim (SMS, email, WhatsApp), bukan dari aplikasi authenticator
SENT_CODE = re.compile(r"dikirim|terkirim|\bsent\b|\bsms\b|e-?mail|whats ?app", re.IGNORECASE)


def outside(origin: str | None) -> str:
    """Asal alamatnya disebut agar pemilik bisa menambahkannya ke brankas bila memang perlu."""
    if not origin or origin == "null":
        return OUTSIDE
    return f"{OUTSIDE[:-1]}: {origin[:120]}. Tambahkan ke Alamat lain di brankas bila memang perlu."


LOGIN_FAILED = (
    "Gagal masuk 2 kali. Periksa username dan password di tab Brankas; akun ini tidak dipakai "
    "lagi sampai passwordnya diganti atau dikonfirmasi."
)
OTP_TIMEOUT = "Kode OTP tidak dimasukkan dalam batas waktu."
APP_UNREACHABLE = "Aplikasi tidak bisa dibuka: situsnya lambat atau alamatnya salah. Coba lagi."
NAME_UNKNOWN = (
    "Alamat aplikasi tidak ditemukan di jaringan. Periksa alamatnya di brankas dan sambungan "
    "internet komputer ini, lalu coba lagi."
)


def net_error(exc: PlaywrightError) -> str:
    found = NET_ERROR.search(str(exc))
    return found.group(0) if found else type(exc).__name__


class Stop(Exception):
    """Putaran berhenti dengan penjelasan untuk pengguna."""

    def __init__(self, message: str, *, status: str = "failed", login_failed: bool = False):
        super().__init__(message)
        self.message = message
        self.status = status
        self.login_failed = login_failed
        # Kerja di aplikasi: riwayat role saat berhenti (diisi live.work)
        self.memory: dict | None = None


# Sekali gulir: kira-kira satu layar
SCROLL_PIXELS = 600
# Benar bila Enter pada elemen yang terfokus sama dengan menekan tombol atau tautan
PRESSES_BUTTON = """() => {
  let el = document.activeElement;
  while (el && el.shadowRoot && el.shadowRoot.activeElement) el = el.shadowRoot.activeElement;
  if (!el || el.tagName === 'IFRAME') return true;
  return el.matches('a, button, summary, input[type=submit], input[type=button], ' +
    'input[type=image], input[type=reset], input[type=password], [role=button], [role=link], ' +
    '[role=menuitem]');
}"""


# Kolom rahasia yang masih terisi atau tampil di bingkai mana pun
HAS_SECRET = """() => !!document.querySelector('input[type=password], [data-mbuti-secret]')"""
SCRIPT_SECONDS = 15
SCRIPT_LIMIT = 4000
# Token sesi yang bisa terbaca skrip tidak diteruskan ke model
TOKEN_LIKE = re.compile(r"eyJ[\w-]+\.[\w.-]+|[A-Za-z0-9_+/=-]{48,}")
# Elemen di sebuah titik layar: nomor elemennya bila terdaftar
AT_POINT = """([x, y]) => {
  let el = document.elementFromPoint(x, y);
  while (el && el.shadowRoot && el.shadowRoot.elementFromPoint(x, y) &&
         el.shadowRoot.elementFromPoint(x, y) !== el) el = el.shadowRoot.elementFromPoint(x, y);
  if (!el) return null;
  const listed = el.closest('[data-mbuti-ref]');
  const name = (el.getAttribute('aria-label') || el.innerText || el.getAttribute('title') || '')
    .replace(/\\s+/g, ' ').trim().slice(0, 60);
  return {ref: listed ? Number(listed.getAttribute('data-mbuti-ref')) : null, name};
}"""
FOCUSED = """() => {
  let el = document.activeElement;
  while (el && el.shadowRoot && el.shadowRoot.activeElement) el = el.shadowRoot.activeElement;
  if (!el) return {};
  return {type: el.type || '', autocomplete: el.getAttribute('autocomplete') || '',
    name: el.getAttribute('aria-label') || el.name || el.placeholder || '', selector: el.id || ''};
}"""


# Isi kolom di sekitar sebuah tombol: formulir atau jendelanya
FORM_VALUES = """el => {
  const root = el.closest('form, [role=dialog], [aria-modal=true], .modal') || document;
  const found = [];
  for (const f of root.querySelectorAll('input, textarea, select')) {
    if (['hidden', 'password', 'search', 'button', 'submit'].includes(f.type)) continue;
    if (f.hasAttribute('data-mbuti-secret')) continue;
    const value = ['checkbox', 'radio'].includes(f.type) ? (f.checked ? 'dicentang' : '') : f.value;
    const label = f.name || f.getAttribute('aria-label') || f.placeholder || f.type;
    if (value) found.push([label.slice(0, 80), String(value).slice(0, 200)]);
  }
  return found;
}"""


# Isi kolom tulis yang sedang tampak di layar
SHOWN_VALUES = """() => [...document.querySelectorAll('input, textarea')]
  .filter(f => !['hidden', 'password', 'search', 'checkbox', 'radio', 'button', 'submit']
    .includes(f.type) && !f.hasAttribute('data-mbuti-secret'))
  .filter(f => f.getClientRects().length && getComputedStyle(f).visibility !== 'hidden')
  .map(f => f.value.replace(/\\s+/g, ' ').trim()).filter(Boolean)"""


class Refused(Exception):
    """Satu tindakan ditolak program; saat belajar, model diberi tahu dan boleh memilih lain."""


class Cancelled(Exception):
    """Pengguna menghentikan putaran."""


def _blank(observation: dict) -> bool:
    return not observation["elements"] and len(observation["text"].strip()) < BLANK_TEXT


class Hooks(Protocol):
    async def event(
        self, message: str, status: str = "done", step_no: int | None = None, shot=None
    ) -> int: ...

    async def checkpoint(self) -> None: ...

    async def wait_otp(self, question: str, shot) -> str | None: ...

    async def before_risk(self) -> None: ...

    # Mengembalikan perintah terbaru bila pemilik menambahinya selagi role bekerja
    async def remember(self, memory: dict) -> str | None: ...

    async def keep_file(self, name: str, extension: str, source: str, data: bytes) -> str: ...

    async def check_file(self, file_id: str, check: str, detail: str) -> None: ...


@dataclass
class Outcome:
    status: str
    message: str = ""
    outputs: list[dict] = field(default_factory=list)
    pending: dict | None = None
    # Kerja di aplikasi: bagian manual yang tidak cocok dengan layar
    note: str = ""
    # Kerja di aplikasi: bekal untuk melanjutkan sesudah menunggu manusia
    memory: dict | None = None
    # Kerja di aplikasi: ada berkas hasil yang tidak cocok dengan permintaan
    mismatch: bool = False
    # Kerja di aplikasi yang berhasil: langkah untuk jalan pintas berikutnya
    path: list[dict] | None = None
    # Kerja di aplikasi yang lolos pemeriksaan: cara yang layak diingat untuk akun ini
    how: str = ""


class Session:
    """Halaman, penjaga, dan rahasia satu putaran."""

    def __init__(
        self,
        page,
        context,
        gate: RequestGate,
        creds: Credentials,
        hooks: Hooks,
        proxy: AddressProxy,
    ):
        self.page = page
        self.context = context
        # Teks yang baru muncul sesudah klik terakhir (isi jendela rincian, dll.)
        self.appeared = ""
        self.gate = gate
        self.proxy = proxy
        self.creds = creds
        self.hooks = hooks
        self.accept_dialogs = False
        self.login_failures = 0
        self.logged_in = False
        self._codes: set[str] = set()
        # Halaman ini sudah dijalankani skrip role, jadi dimuat ulang sebelum rahasia diisikan
        self.scripted = False
        # Banyaknya kotak konfirmasi yang pernah muncul
        self.dialogs = 0
        # Pelaku yang sedang bekerja di sesi ini, untuk melanjutkan tanpa membuka ulang
        self.agent = None
        # Diisi hanya bila sesi ini menerima berkas (kerja di aplikasi)
        self.captures = False
        self.received: list[Received] = []
        self.refused_files: list[str] = []
        self.arriving: set[asyncio.Task] = set()

    # ---------- berkas ----------

    def expect(self, job) -> None:
        task = asyncio.ensure_future(job)
        self.arriving.add(task)
        task.add_done_callback(self.arriving.discard)

    def _from_app(self, url: str) -> bool:
        if url.startswith("data:"):
            return request_origin(self.page.url) in self.creds.origins
        return request_origin(url.removeprefix("blob:")) in self.creds.origins

    async def download(self, found) -> None:
        name = found.suggested_filename
        if not self._from_app(found.url):
            self.refused_files.append(f"{name}: bukan dari alamat yang terdaftar")
            return
        try:
            path = await found.path()
            if os.path.getsize(path) > MAX_BYTES:
                self.refused_files.append(f"{name}: lebih dari 15 MB")
                return
            data = Path(path).read_bytes()
        except (PlaywrightError, OSError):
            self.refused_files.append(f"{name}: unduhan gagal")
            return
        self.received.append(Received(name, data, "download"))

    async def print_page(self, page, source: str) -> None:
        if request_origin(page.url) not in self.creds.origins:
            return
        try:
            title = await page.title()
            data = await page.pdf(print_background=True, format="A4")
        except PlaywrightError:
            self.refused_files.append("Halaman tidak bisa disimpan sebagai PDF")
            return
        self.received.append(Received(f"{title or 'halaman'}.pdf", data, source))

    async def new_tab(self, page) -> None:
        """Halaman di tab baru disimpan sebagai PDF, lalu ditutup."""
        downloads: list = []
        page.on("download", lambda found: downloads.append(found))
        with contextlib.suppress(PlaywrightError):
            await page.wait_for_load_state("domcontentloaded", timeout=settings.BROWSER_TIMEOUT_MS)
            await page.wait_for_load_state("networkidle", timeout=4000)
        await asyncio.sleep(DOWNLOAD_GRACE_SECONDS)
        if downloads:
            for found in downloads:
                await self.download(found)
        else:
            await self.print_page(page, "new_tab")
        with contextlib.suppress(PlaywrightError):
            await page.close()

    async def collect(self) -> tuple[list[Received], list[str]]:
        """Berkas yang datang sejak pemanggilan terakhir, beserta yang ditolak."""
        if not self.captures:
            return [], []
        await asyncio.sleep(DOWNLOAD_GRACE_SECONDS)
        if self.arriving:
            await asyncio.wait(set(self.arriving), timeout=settings.BROWSER_TIMEOUT_MS / 1000)
        with contextlib.suppress(PlaywrightError):
            if await self.page.evaluate(
                f"() => document.documentElement.hasAttribute('{PRINT_MARK}')"
            ):
                await self.page.evaluate(
                    f"() => document.documentElement.removeAttribute('{PRINT_MARK}')"
                )
                await self.print_page(self.page, "print")
        found, refused = self.received[:], self.refused_files[:]
        self.received.clear()
        self.refused_files.clear()
        return found, refused

    # ---------- membaca ----------

    async def pause(self) -> None:
        await asyncio.sleep(settings.BROWSER_ACTION_DELAY_MS / 1000)

    async def settle(self) -> None:
        for state, limit in (
            ("domcontentloaded", settings.BROWSER_TIMEOUT_MS),
            ("networkidle", 1500),
        ):
            with contextlib.suppress(PlaywrightError):
                await self.page.wait_for_load_state(state, timeout=limit)
        await self.quiet()
        await self.pause()

    async def quiet(self) -> None:
        """
        Tunggu permintaan yang berjalan selesai. Aplikasi satu halaman tidak memuat ulang,
        jadi keadaan muat halaman saja tidak menandakan jawaban server sudah datang.
        """
        started = time.monotonic()
        total = settings.BROWSER_TIMEOUT_MS / 1000
        calm_since = None
        while True:
            now = time.monotonic()
            if self.gate.active:
                calm_since = None
                # Kiriman data ditunggu lebih lama daripada permintaan baca
                limit = total if self.gate.writing() else min(total, READ_WAIT_SECONDS)
                if now - started >= limit:
                    return
            elif calm_since is None:
                calm_since = now
            elif now - calm_since >= QUIET_SECONDS:
                return
            await asyncio.sleep(0.05)

    async def observe(self) -> dict:
        observation = await self._read_page()
        for reopen in (False, True):
            if not _blank(observation):
                break
            if reopen:
                # Dibuka ulang dengan goto (GET), bukan reload, agar tidak ada kiriman terulang
                with contextlib.suppress(PlaywrightError):
                    await self._open(self.page.url)
                await self.settle()
                observation = await self._read_page()
            until = time.monotonic() + BLANK_WAIT_SECONDS
            while _blank(observation) and time.monotonic() < until:
                await asyncio.sleep(1)
                observation = await self._read_page()
        return observation

    async def _read_page(self) -> dict:
        for attempt in range(3):
            try:
                return await self.page.evaluate(PAGE_SCRIPT)
            except PlaywrightError:
                # Halaman sedang berpindah
                if attempt == 2:
                    raise Stop(APP_UNREACHABLE) from None
                await self.settle()
        raise Stop(APP_UNREACHABLE)

    def redact(self, text: str) -> str:
        """Rahasia yang ikut tampil di halaman tidak boleh sampai ke model atau catatan."""
        for secret in (self.creds.password, self.creds.username, *self._codes):
            if len(secret) >= 3:
                index = text.lower().find(secret.lower())
                while index >= 0:
                    text = text[:index] + HIDDEN + text[index + len(secret) :]
                    index = text.lower().find(secret.lower(), index + len(HIDDEN))
        return text

    def check_page(self) -> None:
        if self.gate.blocked_pages:
            raise Stop(outside(self.gate.blocked_pages[-1]))
        if request_origin(self.page.url) not in self.creds.origins:
            raise Stop(outside(request_origin(self.page.url)))

    async def screenshot(self) -> bytes | None:
        """WebP dengan kolom rahasia ditutup."""
        try:
            raw = await self.page.screenshot(
                type="png",
                mask=[
                    self.page.locator("input[type=password]"),
                    self.page.locator("[data-mbuti-secret]"),
                ],
                # Warna bawaan merah muda menyala terlihat seperti galat tampilan
                mask_color="#4b5563",
                timeout=settings.BROWSER_TIMEOUT_MS,
            )
        except PlaywrightError:
            return None
        image = Image.open(io.BytesIO(raw)).convert("RGB")
        if image.width > SHOT_WIDTH:
            image.thumbnail((SHOT_WIDTH, image.height))
        output = io.BytesIO()
        image.save(output, "WEBP", quality=70)
        return output.getvalue()

    # ---------- bertindak ----------

    def locate(self, element: dict):
        return self.page.locator(f'[data-mbuti-ref="{int(element["ref"])}"]')

    async def _open(self, url: str) -> None:
        await self.page.goto(url, wait_until="domcontentloaded", timeout=OPEN_TIMEOUT_MS)

    async def goto(self) -> None:
        # Gangguan sesaat (situs lambat, jaringan tersendat) dicoba lagi dengan jeda makin lama
        host = urlsplit(self.creds.url).hostname or ""
        for wait in (*GOTO_WAITS, None):
            self.gate.reset()
            self.proxy.unresolved.clear()
            self.proxy.unconnected.clear()
            try:
                await self._open(self.creds.url)
                break
            except PlaywrightError as exc:
                if self.gate.blocked_pages:
                    raise Stop(outside(self.gate.blocked_pages[-1])) from None
                logger.warning(
                    "Gagal membuka %s: %s; nama tidak ditemukan: %s; tidak tersambung: %s",
                    request_origin(self.creds.url),
                    net_error(exc),
                    sorted(set(self.proxy.unresolved)) or "-",
                    sorted(set(self.proxy.unconnected)) or "-",
                )
                if wait is None:
                    if host in self.proxy.unresolved:
                        raise Stop(NAME_UNKNOWN) from None
                    raise Stop(APP_UNREACHABLE) from None
                await asyncio.sleep(wait)
        await self.settle()
        self.check_page()

    async def _act(self, action) -> None:
        try:
            await action
        except PlaywrightError as exc:
            # Pesan Playwright tidak diteruskan (bisa memuat isi kolom); hanya sebabnya dikenali
            if "intercepts pointer events" in str(exc):
                raise Refused(COVERED) from None
            raise Refused("Elemen tidak bisa dipakai.") from None

    async def fill(self, element: dict, value: str) -> None:
        if element["role"] != "textbox" or element.get("disabled"):
            raise Refused("Elemen itu bukan kolom isian.")
        if element.get("type") == "password":
            raise Refused("Kolom password hanya boleh diisi password dari brankas.")
        if element.get("type") == "file":
            raise Refused("Unggah berkas belum didukung.")
        if is_card_field(element):
            raise Stop(PAYMENT)
        await self._act(self.locate(element).fill(value, timeout=settings.BROWSER_TIMEOUT_MS))
        await self.pause()

    async def select(self, element: dict, value: str) -> None:
        if element.get("tag") != "select":
            raise Refused("Elemen itu bukan daftar pilihan.")
        options = element.get("options", [])
        match = next((o for o in options if o.strip().lower() == value.strip().lower()), None)
        if match is None:
            raise Refused(f"Pilihan tidak ada. Yang tersedia: {', '.join(options[:10])}.")
        await self._act(
            self.locate(element).select_option(label=match, timeout=settings.BROWSER_TIMEOUT_MS)
        )
        await self.pause()

    async def check(self, element: dict) -> None:
        if element.get("role") not in ("checkbox", "radio"):
            raise Refused("Elemen itu bukan kotak centang.")
        await self._act(self.locate(element).check(timeout=settings.BROWSER_TIMEOUT_MS))
        await self.pause()

    async def hover(self, element: dict | None, text: str = "") -> None:
        """Arahkan kursor; menu yang baru tampil saat kursor di atasnya ikut muncul."""
        if element is not None:
            locator = self.locate(element)
        else:
            locator = self.page.get_by_text(text).filter(visible=True).first
        await self._act(locator.hover(timeout=settings.BROWSER_TIMEOUT_MS))
        await self.pause()

    async def scroll(self, element: dict | None, up: bool) -> None:
        """Gulir di atas elemen (daftar di dalam jendela) atau di tengah layar."""
        if element is not None:
            await self._act(self.locate(element).hover(timeout=settings.BROWSER_TIMEOUT_MS))
        else:
            size = self.page.viewport_size or {"width": 1280, "height": 720}
            await self.page.mouse.move(size["width"] / 2, size["height"] / 2)
        await self.page.mouse.wheel(0, -SCROLL_PIXELS if up else SCROLL_PIXELS)
        await self.settle()

    async def press_key(self, element: dict | None, key: str, free: bool = False) -> None:
        """
        Satu tombol atau gabungan tombol. Tanpa `free` (brankas: tanya dulu), Enter tidak
        menekan tombol atau tautan: yang itu lewat click agar bisa disetujui pemilik.
        """
        if element is not None:
            await self._act(self.locate(element).focus(timeout=settings.BROWSER_TIMEOUT_MS))
        if not free and key.endswith("Enter") and await self.page.evaluate(PRESSES_BUTTON):
            raise Refused("Tombol atau tautan ditekan dengan click, bukan Enter.")
        try:
            await self.page.keyboard.press(key)
        except PlaywrightError:
            raise Refused(f"Tombol papan ketik {key} tidak dikenal.") from None
        await self.settle()

    async def type_text(self, text: str) -> None:
        """Ketik pada bagian yang sedang aktif, mis. daftar atau kalender buatan sendiri."""
        focused = await self.page.evaluate(FOCUSED)
        if focused.get("type") == "password":
            raise Refused("Kolom password hanya boleh diisi password dari brankas.")
        if is_card_field(focused):
            raise Stop(PAYMENT)
        await self._act(self.page.keyboard.type(text, delay=20))
        await self.settle()

    async def form_values(self, element: dict) -> list:
        """Yang akan ikut terkirim bila tombol itu ditekan, sebatas yang berupa kolom."""
        try:
            return await self.locate(element).evaluate(FORM_VALUES, timeout=3000)
        except PlaywrightError:
            return []

    async def shown_values(self) -> set[str]:
        found: set[str] = set()
        for frame in self.page.frames:
            with contextlib.suppress(PlaywrightError):
                found.update(await frame.evaluate(SHOWN_VALUES))
        return found

    async def at_point(self, x: float, y: float) -> dict | None:
        return await self.page.evaluate(AT_POINT, [x, y])

    async def mouse(self, point: tuple[float, float], to: tuple | None, double: bool) -> None:
        """Klik, klik ganda, atau geser pada titik layar mana pun."""
        url, before = self.page.url, await self._body_text()
        if to:
            await self.page.mouse.move(*point)
            await self.page.mouse.down()
            await self.page.mouse.move(*to, steps=12)
            await self.page.mouse.up()
        elif double:
            await self.page.mouse.dblclick(*point)
        else:
            await self.page.mouse.click(*point)
        await self.settle()
        await self._remember_appeared(url, before)

    async def script(self, code: str) -> str:
        """
        Jalankan JavaScript buatan role di dalam halaman. Tidak dijalankan selagi ada kolom
        rahasia; sesudahnya tujuan baru di luar alamat terdaftar diputus.
        """
        for frame in self.page.frames:
            with contextlib.suppress(PlaywrightError):
                if await frame.evaluate(HAS_SECRET):
                    raise Refused("Skrip tidak dijalankan selagi ada kolom password atau kode.")
        self.gate.sealed = self.proxy.sealed = self.scripted = True
        try:
            result = await asyncio.wait_for(
                self.page.evaluate("async () => {\n" + code + "\n}"), SCRIPT_SECONDS
            )
        except TimeoutError:
            raise Stop("Skrip role tidak selesai, jadi halaman ditutup.") from None
        except PlaywrightError as exc:
            reason = self.redact(str(exc).splitlines()[0])[:300]
            raise Refused(f"Skrip gagal: {reason}") from None
        await self.settle()
        self.check_page()
        found = result if isinstance(result, str) else json.dumps(result, ensure_ascii=False)
        return TOKEN_LIKE.sub(HIDDEN, self.redact(found))[:SCRIPT_LIMIT]

    async def visit(self, url: str) -> None:
        """Buka alamat lain di aplikasi, mis. jalur cadangan yang tertulis di panduan."""
        self.gate.reset()
        try:
            await self._open(url)
        except PlaywrightError:
            if self.gate.blocked_pages:
                raise Stop(outside(self.gate.blocked_pages[-1])) from None
            raise Refused("Alamat itu tidak bisa dibuka.") from None
        await self.settle()
        self.check_page()

    async def click(self, element: dict) -> None:
        url, before = self.page.url, await self._body_text()

        async def press(limit: int = settings.BROWSER_TIMEOUT_MS) -> None:
            await self._act(self.locate(element).click(timeout=limit))

        try:
            # Penghalang kelihatan dalam beberapa detik; menunggu batas penuh hanya memperlambat
            await press(COVER_CHECK_MS)
        except Refused as refused:
            if str(refused) != COVERED:
                # Bukan tertutup: mungkin hanya lambat muncul, jadi diberi batas penuh
                await press()
                await self.settle()
                await self._remember_appeared(url, before)
                return
            # Jendela atau gambar besar yang menghalangi: dicoba dua gerakan yang berlaku di
            # situs mana pun (Esc, klik di luarnya); sesudah tiap cara, klik dicoba lagi. Bila
            # tetap tertutup, penolakan sampai ke model, yang melihat gambarnya dan memilih
            # sendiri apa yang ditutup
            for close in (self._press_escape, self._click_outside):
                await close()
                # Yang dibandingkan: halaman sesudah penghalang tertutup, sebelum klik diulang
                url, before = self.page.url, await self._body_text()
                try:
                    await press(COVER_CHECK_MS)
                    break
                except Refused as again:
                    if str(again) != COVERED:
                        raise
            else:
                raise Refused(COVERED) from None
        await self.settle()
        await self._remember_appeared(url, before)

    async def _press_escape(self) -> None:
        await self.page.keyboard.press("Escape")
        await self.settle()

    async def _click_outside(self) -> None:
        # Pojok layar: bagian latar di luar jendela
        await self.page.mouse.click(5, 5)
        await self.settle()

    async def click_text(self, text: str) -> None:
        """Tekan bagian halaman lewat tulisannya, untuk yang tidak masuk daftar elemen."""
        url, before = self.page.url, await self._body_text()
        locator = self.page.get_by_text(text).filter(visible=True).first
        await self._act(locator.click(timeout=settings.BROWSER_TIMEOUT_MS))
        await self.settle()
        await self._remember_appeared(url, before)

    async def _body_text(self) -> str:
        try:
            return await self.page.inner_text("body", timeout=3000)
        except PlaywrightError:
            return ""

    async def _remember_appeared(self, url: str, before: str) -> None:
        """
        Teks yang baru muncul sesudah klik di halaman yang sama (isi jendela rincian, panel, atau
        daftar yang terbuka), dari baris baru pertama sampai terakhir agar nilai yang kebetulan
        sama dengan teks di bawahnya tidak hilang.
        """
        self.appeared = ""
        if self.page.url != url:
            return
        lines = (await self._body_text()).splitlines()
        matcher = difflib.SequenceMatcher(None, before.splitlines(), lines, autojunk=False)
        ops = matcher.get_opcodes()
        added = [(j1, j2) for tag, _, _, j1, j2 in ops if tag != "equal" and j2 > j1]
        if added:
            first, last = added[0][0], added[-1][1]
            self.appeared = "\n".join(x for x in lines[first:last] if x.strip())

    async def page_text(self) -> str:
        try:
            return await self.page.inner_text("body", timeout=settings.BROWSER_TIMEOUT_MS)
        except PlaywrightError:
            raise Refused("Halaman tidak bisa dibaca.") from None

    # ---------- rahasia ----------

    async def secret_value(self, key: str, shot_question: str) -> str:
        if key == "username":
            return self.creds.username
        if key == "password":
            return self.creds.password
        if key == "otp" and self.creds.totp is not None:
            # Kolom "One-time code" pada akun yang punya kunci authenticator hampir selalu meminta
            # kode authenticator. Pemilik hanya ditanya bila halaman menyebut kode yang dikirim.
            try:
                text = await self.page.inner_text("body", timeout=settings.BROWSER_TIMEOUT_MS)
            except PlaywrightError:
                text = ""
            if not SENT_CODE.search(text):
                key = "totp"
        if key == "totp":
            if self.creds.totp is None:
                raise Refused("Akun ini tidak punya kunci authenticator.")
            # Kode yang hampir berganti ditunggu agar tidak kedaluwarsa di tengah pengiriman
            if self.creds.totp.seconds_left(time.time()) < 3:
                await asyncio.sleep(3)
            return self.creds.totp.code_at(time.time())
        if key == "otp":
            code = await self.hooks.wait_otp(shot_question, await self.screenshot())
            if code is None:
                raise Stop(OTP_TIMEOUT)
            return code
        raise Refused("Rahasia tidak dikenal.")

    async def fill_secret(self, element: dict, key: str) -> None:
        """Rahasia hanya diisikan ke kolom yang wajar, pada halaman di alamat terdaftar."""
        self.check_page()
        if self.scripted:
            # Pendengar ketikan yang mungkin dipasang skrip hilang bersama halaman lamanya
            self.scripted = False
            await self.visit(self.page.url)
            raise Refused("Halaman dimuat ulang sebelum mengisi rahasia. Isi sekali lagi.")
        kind = element.get("type", "")
        form = element.get("form")
        if element["role"] != "textbox" or element.get("disabled"):
            raise Refused("Rahasia hanya diisikan ke kolom isian.")
        if form and form.get("action_origin") not in self.creds.origins:
            raise Stop(outside(form.get("action_origin")))
        if key == "password" and kind != "password":
            raise Refused("Password hanya diisikan ke kolom password.")
        if key == "username" and kind not in ("", "text", "email", "tel"):
            raise Refused("Username hanya diisikan ke kolom teks atau email.")
        if key in ("totp", "otp") and kind not in ("", "text", "number", "tel", "password"):
            raise Refused("Kode hanya diisikan ke kolom kode.")
        value = await self.secret_value(
            key, "Aplikasi meminta kode OTP yang dikirim ke ponsel atau email Anda."
        )
        if key in ("totp", "otp"):
            self._codes.add(value)
        # Halaman bisa berubah selama menunggu kode OTP
        if key == "otp":
            self.check_page()
            element = await self.refresh_element(element)
        locator = self.locate(element)
        await self._act(
            locator.evaluate("(el, key) => el.setAttribute('data-mbuti-secret', key)", key)
        )
        await self._act(locator.fill(value, timeout=settings.BROWSER_TIMEOUT_MS))
        await self.pause()

    async def refresh_element(self, element: dict) -> dict:
        found = match_element(await self.observe(), element)
        if found is None:
            raise Stop("Kolom kode OTP sudah tidak ada. Jalankan lagi.")
        return found

    async def is_login_click(self, element: dict) -> bool:
        """Tombol yang mengirim formulir masuk: formulirnya berisi rahasia yang diisi program."""
        if element.get("role") not in ("button", "link") or click_risk(element) in (
            "delete",
            "payment",
        ):
            return False
        try:
            return await self.locate(element).evaluate(
                """el => {
                  const scope = el.form || el.closest('form') || document;
                  const shown = e => e.getClientRects().length > 0;
                  const skipped = ['hidden', 'submit', 'button', 'checkbox', 'radio'];
                  const fields = [...scope.querySelectorAll('input, textarea')]
                    .filter(e => shown(e) && !skipped.includes(e.type));
                  const secrets = fields.filter(e => e.hasAttribute('data-mbuti-secret'));
                  const passwords = fields.filter(e => e.type === 'password');
                  // Formulir ganti password punya beberapa kolom password
                  return secrets.length > 0 && fields.length <= 4 && passwords.length <= 1
                    && passwords.every(e => e.hasAttribute('data-mbuti-secret'));
                }"""
            )
        except PlaywrightError:
            return False

    async def login_click(self, element: dict) -> bool:
        """Tekan tombol masuk. False bila halamannya tetap meminta rahasia yang sama."""
        probe = await self.locate(element).evaluate(
            """el => {
              const scope = el.form || el.closest('form') || document;
              const found = [...scope.querySelectorAll('[data-mbuti-secret]')]
                .filter(e => e.getAttribute('data-mbuti-secret') !== 'username');
              if (!found.length) return null;
              const last = found[found.length - 1];
              return last.id ? '#' + CSS.escape(last.id)
                : last.name ? `input[name="${CSS.escape(last.name)}"]` : 'input[type=password]';
            }"""
        )
        with self.gate.permit():
            await self.click(element)
        self.check_page()
        failed = False
        if probe:
            field = self.page.locator(probe).first
            with contextlib.suppress(PlaywrightError):
                await field.wait_for(state="hidden", timeout=LOGIN_GONE_MS)
            with contextlib.suppress(PlaywrightError):
                failed = await field.is_visible()
        if failed:
            self.login_failures += 1
            if self.login_failures >= MAX_LOGIN_FAILURES:
                raise Stop(LOGIN_FAILED, login_failed=True)
            return False
        # Langkah username saja belum berarti sudah masuk
        self.logged_in = self.logged_in or bool(probe)
        return True

    async def state(self) -> dict | None:
        try:
            return await self.context.storage_state()
        except PlaywrightError:
            return None


def normal(name: str) -> str:
    return " ".join(name.lower().split())


def match_element(observation: dict, target: dict, *, reading: bool = False) -> dict | None:
    """
    Elemen yang sama dengan sasaran langkah: selektor yang tetap cocok perannya dan namanya,
    atau satu-satunya elemen dengan peran dan nama itu. Teks yang dibaca boleh berganti isi.
    """
    candidates = [*observation["elements"], *observation["readables"]]
    selector, role = target.get("selector", ""), target.get("role", "")
    name = normal(target.get("name", ""))
    for item in candidates:
        if item["selector"] == selector and item["role"] == role:
            if reading or normal(item["name"]) == name:
                return item
    if reading:
        return None
    same = [i for i in observation["elements"] if i["role"] == role and normal(i["name"]) == name]
    return same[0] if len(same) == 1 and name else None


@contextlib.asynccontextmanager
async def open_session(
    creds: Credentials,
    hooks: Hooks,
    storage_state: dict | None = None,
    *,
    captures: bool = False,
) -> AsyncIterator[Session]:
    async with AddressProxy(creds.origins) as proxy, async_playwright() as playwright:
        browser = await playwright.chromium.launch(
            headless=settings.BROWSER_HEADLESS,
            chromium_sandbox=settings.BROWSER_SANDBOX,
            # Variabel lingkungan worker tidak diwariskan ke peramban
            env={k: v for k, v in os.environ.items() if k in BROWSER_ENV},
            # "<-loopback>": alamat localhost pun lewat perantara dan ikut diperiksa
            proxy={"server": proxy.url, "bypass": "<-loopback>"},
            args=["--force-webrtc-ip-handling-policy=disable_non_proxied_udp"],
        )
        try:
            context = await browser.new_context(
                viewport=VIEWPORT,
                locale="id-ID",
                storage_state=storage_state,
                service_workers="block",
                accept_downloads=captures,
            )
            if captures:
                await context.add_init_script(PRINT_HOOK)
            context.set_default_timeout(settings.BROWSER_TIMEOUT_MS)
            gate = RequestGate(creds.origins)
            await context.route("**/*", gate.handle)
            await context.route_web_socket("**/*", gate.handle_socket)
            context.on("response", gate.saw_response)
            context.on("request", gate.started)
            context.on("requestfinished", gate.ended)
            context.on("requestfailed", gate.ended)
            page = await context.new_page()
            session = Session(page, context, gate, creds, hooks, proxy)
            session.captures = captures
            if captures:
                page.on("download", lambda found: session.expect(session.download(found)))

            async def dialog(found) -> None:
                session.dialogs += 1
                with contextlib.suppress(PlaywrightError):
                    if session.accept_dialogs:
                        await found.accept()
                    else:
                        await found.dismiss()

            async def popup(other) -> None:
                if other is page:
                    return
                if captures:
                    session.expect(session.new_tab(other))
                    return
                with contextlib.suppress(PlaywrightError):
                    await other.close()

            page.on("dialog", lambda found: asyncio.ensure_future(dialog(found)))
            context.on("page", lambda other: asyncio.ensure_future(popup(other)))
            yield session
        finally:
            with contextlib.suppress(PlaywrightError):
                await browser.close()
