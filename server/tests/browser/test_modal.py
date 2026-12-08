from pathlib import Path

from playwright.async_api import async_playwright

SCRIPT = (Path(__file__).parents[2] / "app/services/browser/page.js").read_text()
PAGE = """
<button>Senin</button>
<div class="modal show" aria-modal="true" style="position:fixed;inset:0;background:#0008">
  <div style="margin:100px;background:#fff"><button>Kemarin</button><button>Simpan</button></div>
</div>
<ul style="position:fixed;top:10px;left:300px;z-index:9">
  <li><button>Pilihan</button></li>
</ul>
"""


async def test_only_what_the_dialog_leaves_reachable_is_offered():
    async with async_playwright() as playwright:
        browser = await playwright.chromium.launch()
        page = await browser.new_page()
        await page.set_content(PAGE)
        names = [element["name"] for element in (await page.evaluate(SCRIPT))["elements"]]
        await browser.close()
    assert names == ["Kemarin", "Simpan", "Pilihan"]
