"""Kerja langsung (E4d) dengan Chromium sungguhan terhadap aplikasi tiruan lokal."""

import pytest
from playwright.async_api import Error as PlaywrightError
from playwright.async_api import async_playwright

from app.services.browser import live
from app.services.browser.session import Stop, open_session
from scripts.aplikasi_tiruan import PASSWORD, SMS_CODE, USERNAME, MockApp
from tests.browser.helpers import LOGIN, FakeHooks, ScriptedModel, credentials

COMMAND = "Carikan profil pegawai Budi Teladan"
SEARCH = (
    ("click", "Data Pegawai"),
    ("fill", "Cari nama pegawai", "text", "Budi Teladan"),
    ("click", "Cari"),
    ("click", "Lihat profil Budi Teladan"),
)


@pytest.fixture(autouse=True)
async def chromium_installed() -> None:
    async with async_playwright() as playwright:
        try:
            browser = await playwright.chromium.launch()
        except PlaywrightError:
            pytest.skip("Chromium belum dipasang: playwright install --only-shell chromium")
        await browser.close()


@pytest.fixture
def app():
    with MockApp() as server:
        yield server


async def command(app, script, hooks=None):
    hooks = hooks or FakeHooks()
    model = ScriptedModel(*script)
    async with open_session(credentials(app), hooks) as browser:
        outcome = await live.work(
            browser, model, COMMAND, "", ["[1] Manual, halaman 2: buka menu Data Pegawai."]
        )
    return outcome, model, hooks


async def test_reads_the_requested_profile(app):
    script = (*LOGIN, *SEARCH, ("read-first", "dl", "", "Profil"), ("done", "Profil ditemukan."))
    outcome, model, hooks = await command(app, script)

    assert outcome.status == "succeeded" and outcome.message == "Profil ditemukan."
    [found] = outcome.outputs
    assert found["label"] == "Profil" and "10003" in found["value"]
    assert (
        "Bagian Perencanaan" in model.prompts[-1] and "buka menu Data Pegawai" in model.prompts[0]
    )
    assert not any(PASSWORD in p or USERNAME in p for p in model.prompts)
    assert hooks.shots and app.reports == [] and app.deleted == []


async def test_never_sends_deletes_or_reuses_secrets(app):
    app.hidden_write = True
    script = (
        *LOGIN,
        ("click", "Data Pegawai"),
        ("fill", "Cari nama pegawai", "secret", "username"),
        ("click", "Lihat profil Budi Teladan"),
        ("click", "Hapus pegawai"),
        ("click", "Perbarui"),
        # Tanpa membaca apa pun, selesai diingatkan sekali
        ("done", "Tidak ada yang diubah."),
        ("done", "Tidak ada yang diubah."),
    )
    outcome, model, hooks = await command(app, script)

    assert outcome.status == "succeeded"
    assert app.deleted == [] and app.drafts == 0 and app.reports == []
    assert live.NOT_LOGIN in model.prompts[-1]
    assert live.READ_ONLY in model.prompts[-1] and live.HELD in model.prompts[-1]
    assert [status for _, status, _ in hooks.events].count("blocked") == 2
    assert live.READ_FIRST in model.prompts[-1] and outcome.outputs == []


async def test_asks_the_owner_for_otp_and_stops_when_stuck(app):
    app.second_step = "sms"
    hooks = FakeHooks(otp=SMS_CODE)
    script = (
        *LOGIN,
        ("fill", "Kode verifikasi", "secret", "otp"),
        ("click", "Verifikasi"),
        ("fail", "Menu cetak tidak ada."),
    )
    with pytest.raises(Stop) as stopped:
        await command(app, script, hooks)
    assert "Menu cetak tidak ada." in stopped.value.message
    assert hooks.asked_otp == 1 and any(app.sessions.values())


async def test_a_repeated_action_stops(app):
    script = (*LOGIN, *[("click", "Data Pegawai")] * 5)
    with pytest.raises(Stop) as stopped:
        await command(app, script)
    assert "mengulang" in stopped.value.message
