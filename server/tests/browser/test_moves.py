"""Gerakan bantu: menunggu, menggulir, dan papan ketik tidak boleh menjadi jalan mengubah data."""

import time

from app.services.browser import runner
from app.services.browser.session import PRESSES_BUTTON
from tests.browser.helpers import LOGIN
from tests.browser.test_live import app, command  # noqa: F401


async def test_wait_scroll_and_keys_are_carried_out_and_noted(app):  # noqa: F811
    script = (*LOGIN, ("wait", "1"), ("scroll", "bawah"), ("key", "escape"), ("key", "F5"))
    outcome, model, _ = await command(app, script)
    history = "\n".join(outcome.memory["history"])
    for line in ("Menunggu 1 detik", "Gulir ke bawah", "Tekan Escape di papan ketik"):
        assert line in history
    assert "Tombol papan ketik itu tidak tersedia" in history
    assert not outcome.memory["sent"] and all(model.images)


async def test_enter_never_presses_a_button_or_link(app):  # noqa: F811
    from playwright.async_api import async_playwright

    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page()
        await page.set_content(
            '<input id="a"><button id="b">Hapus</button><a id="c" href="#">x</a>'
        )
        found = {}
        for ref in "abc":
            await page.focus(f"#{ref}")
            found[ref] = await page.evaluate(PRESSES_BUTTON)
        await browser.close()
    assert found == {"a": False, "b": True, "c": True}


def test_an_unavailable_strong_model_rests_only_for_app_work():
    models = {"thorough": "kuat", "balanced": "sedang", "fallback": "cadangan"}
    backup = runner.settings.BROWSER_BACKUP_MODEL
    runner._resting["kuat"] = time.monotonic() + 60
    try:
        assert runner._order(models, True, browsing=True) == [backup, "sedang", "cadangan"]
        assert runner._order(models, True) == ["kuat", "sedang", "cadangan"]
    finally:
        runner._resting.clear()
    assert runner._order(models, True, browsing=True)[:2] == ["kuat", backup]
