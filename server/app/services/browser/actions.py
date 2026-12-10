"""Mencari sasaran langkah dan menekan tombol yang sudah disetujui."""

import asyncio
import time

from app.core.config import settings
from app.services.browser.session import CAPTCHA, Refused, Session, Stop, match_element

NOTHING_SENT = "Tombol ditekan, tetapi TIDAK ADA data yang terkirim dan halaman tidak berpindah."


async def find_target(session: Session, step: dict) -> tuple[dict | None, dict]:
    """Tunggu sasaran langkah muncul. Mengembalikan (elemen, pengamatan terakhir)."""
    deadline = time.monotonic() + settings.BROWSER_TIMEOUT_MS / 1000
    while True:
        observation = await session.observe()
        if observation["captcha"]:
            raise Stop(CAPTCHA)
        found = match_element(observation, step["target"], reading=step["action"] == "read")
        if found is not None:
            return found, observation
        # Halaman masuk sudah tampil penuh: tidak perlu menunggu kolom yang memang tidak ada
        if step["login"] and not observation["password_visible"] and observation["elements"]:
            if time.monotonic() > deadline - settings.BROWSER_TIMEOUT_MS / 1000 + 1.5:
                return None, observation
        if time.monotonic() > deadline:
            return None, observation
        await asyncio.sleep(0.4)


NO_NOTICE = "Aplikasi tidak menampilkan pesan."


async def _message(session: Session) -> str:
    """
    Pesan yang ditampilkan aplikasi sesudah pengiriman. Judul atau kepala halaman bukan pesan:
    itu dicatat terus terang agar tidak terbaca sebagai tanda berhasil.
    """
    observation = await session.observe()
    by_role = [r["name"] for r in observation["readables"] if r["role"] in ("status", "alert")]
    if by_role:
        return session.redact(" · ".join(by_role))[:300]
    headings = [r["name"] for r in observation["readables"] if r["tag"] in ("h1", "h2")]
    place = (headings[:1] or [observation["title"]])[0]
    return session.redact(f"{NO_NOTICE} Halaman: {place}")[:300]


async def perform_risk(session: Session, element: dict) -> str:
    """
    Tekan tombol yang disetujui. Bila tidak ada yang terkirim (mis. tombol hanya menutup jendela),
    itu dicatat terus terang pada pesannya, bukan menggagalkan tugas: role dan pemilik membaca
    catatan itu, dan hasil tidak boleh mengaku terkirim.
    """
    before = session.page.url
    session.gate.reset()
    await session.hooks.before_risk()
    session.accept_dialogs = True
    try:
        with session.gate.permit():
            await session.click(element)
    except Refused:
        raise Stop("Tombol tidak bisa ditekan. Tidak ada jaminan apa pun terkirim.") from None
    finally:
        session.accept_dialogs = False
    if session.gate.failed_status is not None:
        raise Stop(f"Aplikasi menolak pengiriman (kode {session.gate.failed_status}).")
    if session.gate.blocked_pages:
        raise Stop("Aplikasi mengalihkan ke halaman di luar alamat terdaftar setelah dikirim.")
    if not session.gate.writes and session.page.url == before:
        return f"{NOTHING_SENT} {await _message(session)}"
    return await _message(session)
