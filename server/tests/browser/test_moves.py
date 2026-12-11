"""Gerakan bantu: menunggu, menggulir, dan papan ketik tidak boleh menjadi jalan mengubah data."""

import pytest

from app.services.browser import live, runner
from app.services.browser.session import PRESSES_BUTTON, Refused, open_session
from tests.browser.helpers import LOGIN, FakeHooks, ScriptedModel, credentials
from tests.browser.test_live import app, command  # noqa: F401


async def test_wait_scroll_and_keys_are_carried_out_and_noted(app):  # noqa: F811
    script = (*LOGIN, ("wait", "1"), ("scroll", "bawah"), ("key", "escape"), ("key", "Tombolaneh"))
    outcome, model, _ = await command(app, script)
    history = "\n".join(outcome.memory["history"])
    for line in ("Menunggu 1 detik", "Gulir ke bawah", "Tekan Escape di papan ketik"):
        assert line in history
    assert "Tombol papan ketik Tombolaneh tidak dikenal" in history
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


def test_app_work_has_its_own_model_order():
    models = {"thorough": "kuat", "balanced": "sedang", "fallback": "cadangan"}
    own = runner.settings.BROWSER_MODEL
    assert runner._order(models, True, browsing=True) == [own, "sedang", "cadangan"]
    assert runner._order(models, True) == ["kuat", "sedang", "cadangan"]


# Aplikasi buatan sendiri: tombolnya bukan tombol, jadi tidak terdaftar sebagai elemen
CUSTOM = (
    """<body style="margin:0"><div style="width:200px;height:100px"
 onmousedown="fetch('/simpan', {method: 'POST', body: 'x'})">Rekam</div>
<p style="margin-top:300px">"""
    + "Keterangan halaman ini. " * 12
)


async def _custom(app, *script, auto=False):  # noqa: F811
    async with open_session(credentials(app), FakeHooks()) as session:
        await session.goto()
        await session.page.set_content(CUSTOM)
        model = ScriptedModel(*script)
        work = live.Work(session, model, "Rekam", "", [], [], {}, live.new_memory(), auto)
        for _ in script:
            observation = await session.observe()
            answer = await model("", "", {})
            work._note_decision(answer, observation, [])
            await work.act(answer, observation)
        return work.memory, session.gate


async def test_a_click_anywhere_is_held_unless_the_vault_allows_changes(app):  # noqa: F811
    memory, gate = await _custom(app, ("mouse", [50, 50]))
    assert "akan mengirim data" in memory["history"][-1] and not memory["sent"]
    memory, gate = await _custom(app, ("mouse", [50, 50]), auto=True)
    assert gate.writes == 1 and memory["sent"] and "DATA TERKIRIM" in "".join(memory["history"])


async def test_a_script_reads_the_page_but_never_sends(app):  # noqa: F811
    code = (
        "fetch('/simpan', {method: 'POST', body: 'x'}).catch(() => {}); "
        "return document.body.innerText"
    )
    memory, gate = await _custom(app, ("script", code), auto=True)
    assert gate.sealed and not gate.writes and not memory["sent"]
    assert any("Rekam" in item["value"] for item in memory["outputs"])


async def test_no_script_runs_beside_a_password_field(app):  # noqa: F811
    async with open_session(credentials(app), FakeHooks()) as session:
        await session.goto()
        await session.page.set_content('<input type="password">')
        with pytest.raises(Refused):
            await session.script("return 1")
        assert not session.gate.sealed


def test_rules_from_the_owner_reach_the_model(app):  # noqa: F811
    class Session:
        creds = credentials(app)

        def redact(self, text):
            return text

    seen = {"url": "u", "title": "t", "elements": [], "readables": [], "text": ""}
    prompt = live.user_prompt(Session(), seen, "x", "", [], [], [], guidance="Jangan mengarang.")
    assert "Aturan dari pemilik" in prompt and "Jangan mengarang." in prompt


async def test_a_helper_button_needs_no_approval_but_a_sending_one_does(app):  # noqa: F811
    filler = "Keterangan halaman ini. " * 12
    page = (
        "<form><button type=button onclick=\"this.textContent='Terisi'\">Saran</button>"
        "<button type=button onclick=\"fetch('/simpan',{method:'POST',body:'x'})\">Simpan</button>"
        f"</form><p>{filler}</p>"
    )
    async with open_session(credentials(app), FakeHooks()) as session:
        await session.goto()
        await session.page.set_content(page)
        work = live.Work(session, None, "x", "", [], [], {}, live.new_memory())
        found = await session.observe()
        by_name = {e["name"]: e for e in found["elements"]}
        step = await work.click(by_name["Saran"], found, "ubah")
        assert step["action"] == "click"
        found = await session.observe()
        by_name = {e["name"]: e for e in found["elements"]}
        outcome = await work.click(by_name["Simpan"], found, "ubah")
        assert outcome.status == "waiting_approval" and not session.gate.writes


async def test_approval_follows_what_is_in_the_form_not_how_it_was_typed(app):  # noqa: F811
    async with open_session(credentials(app), FakeHooks()) as session:
        await session.goto()
        await session.page.set_content(
            "<form><input name=uraian value=Rapat><button type=button>Simpan</button></form>"
            f"<p>{'Keterangan halaman ini. ' * 12}</p>"
        )
        memory = live.new_memory()
        work = live.Work(session, None, "x", "", [], [], {}, memory)
        found = await session.observe()
        button = next(e for e in found["elements"] if e["name"] == "Simpan")
        work.form = await session.form_values(button)
        assert work.form == [["uraian", "Rapat"]]
        memory["approved"] = {"key": "k", "values": [], "target": {}, "form": work.form}
        work.typed["kotak cari"] = "rap"
        assert work._approved_for("k")
        work.form = [["uraian", "Lain"]]
        assert not work._approved_for("k")


async def test_a_held_browser_presses_the_approved_button_on_the_same_page(app):  # noqa: F811
    page = (
        "<form onsubmit='return false'><input id=u name=uraian>"
        "<button type=button onclick=\"fetch('/simpan',{method:'POST',body:u.value})\">Simpan"
        f"</button></form><p>{'Keterangan halaman ini. ' * 12}</p>"
    )
    async with open_session(credentials(app), FakeHooks()) as session:
        await session.goto()
        await session.page.set_content(page)
        memory = live.new_memory()
        work = live.Work(session, None, "x", "", [], [], {}, memory)
        session.agent = work
        found = await session.observe()
        await session.page.fill("#u", "Rapat")
        work.typed["uraian"] = "Rapat"
        button = next(e for e in found["elements"] if e["name"] == "Simpan")
        waiting = await work.click(button, found, "ubah")
        assert waiting.status == "waiting_approval"
        # Yang ditahan tidak memindahkan halaman, jadi isiannya masih ada
        assert await session.page.input_value("#u") == "Rapat"

        approved = {k: waiting.pending[k] for k in ("key", "values", "target", "form")}
        # Tanpa pesan dari aplikasi, "disimpan" perlu bagian halaman yang dibaca sesudahnya
        model = ScriptedModel(("read-page", "Keterangan"), ("done", "Sudah disimpan."))
        outcome = await live.work(
            session, model, "x", "", [], memory={**waiting.memory, "approved": approved}, held=True
        )
        assert outcome.status == "succeeded" and len(outcome.memory["sent"]) == 1
        assert live.HELD in model.prompts[0]


async def test_done_is_refused_while_a_new_entry_is_still_unsent(app):  # noqa: F811
    page = (
        "<form><input id=u name=uraian><textarea id=t></textarea></form>"
        f"<p>Kegiatan berhasil disimpan. {'Keterangan halaman ini. ' * 12}</p>"
    )
    async with open_session(credentials(app), FakeHooks()) as session:
        await session.goto()
        await session.page.set_content(page)
        memory = {**live.new_memory(), "sent": [{"key": "a", "values": []}]}
        memory["outputs"] = [{"label": "Pesan aplikasi", "value": "Kegiatan berhasil disimpan."}]
        memory["decisions"] = [{}]
        work = live.Work(session, None, "x", "", [], [], {}, memory)
        await session.page.fill("#u", "Rapat kedua")
        work.typed["uraian"] = "Rapat kedua"
        done = {"action": "done", "answer": "Kedua kegiatan sudah disimpan."}
        outcome = await work.act(done, await session.observe())
        assert not isinstance(outcome, live.Outcome)
        assert "BELUM tersimpan" in memory["history"][-1] and "Rapat kedua" in memory["history"][-1]
        # Kolom yang dikosongkan, atau formulir yang sudah tertutup, tidak menghalangi
        await session.page.fill("#u", "")
        outcome = await work.act(done, await session.observe())
        assert outcome.status == "succeeded"


async def test_an_unsent_press_names_the_fields_the_form_rejects(app):  # noqa: F811
    page = (
        "<form method=post action='/simpan'><label>Uraian <input name=uraian required></label>"
        "<button>Simpan</button></form>"
    )
    async with open_session(credentials(app), FakeHooks()) as session:
        await session.goto()
        await session.page.set_content(page)
        memory = {**live.new_memory(), "change_granted": True}
        work = live.Work(session, None, "x", "", [], [], {}, memory)
        session.agent = work
        found = await session.observe()
        field = next(e for e in found["elements"] if e["role"] == "textbox")
        assert "(galat:" in live.element_line(session, field)
        button = next(e for e in found["elements"] if e["name"] == "Simpan")
        await work.click(button, found, "ubah")
        assert memory["sent"] == [] and '"Uraian"' in memory["history"][-1], memory["history"]
