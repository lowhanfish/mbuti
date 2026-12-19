"""Kerja di aplikasi dengan Chromium sungguhan terhadap aplikasi tiruan lokal."""

import asyncio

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


async def command(app, script, hooks=None, *, memory=None, rules=None, text=COMMAND, auto=False):
    hooks = hooks or FakeHooks()
    model = ScriptedModel(*script)
    async with open_session(credentials(app), hooks, captures=True) as browser:
        outcome = await live.work(
            browser,
            model,
            text,
            "",
            ["[1] Manual, halaman 2: buka menu Data Pegawai."],
            ["Pencarian pegawai ada di menu Data Pegawai."],
            rules,
            memory,
            auto,
        )
    return outcome, model, hooks


async def test_only_an_address_written_by_a_person_is_opened(app):
    """Jalur cadangan di panduan boleh dibuka; alamat karangan model atau dari halaman tidak."""
    written, other = f"{app.url}/laporan", f"{app.url}/pegawai"
    script = (*LOGIN, ("open", other), ("open", written), *DONE)
    outcome, model, hooks = await command(app, script, text=f"{COMMAND} Cadangan: {written}")
    assert outcome.status == "succeeded", outcome
    assert "DITOLAK: Alamat itu tidak tertulis" in "\n".join(model.prompts)
    opened = [e[0] for e in hooks.events if e[0].startswith("Buka http")]
    assert f"Buka {written}" in opened and f"Buka {other}" not in opened


PROFILE = (*LOGIN, ("click", "Data Pegawai"), ("click", "Lihat profil Budi Teladan"))
DONE = (("done", "Selesai."), ("done", "Selesai."))


async def test_reads_the_requested_profile(app):
    script = (*LOGIN, *SEARCH, ("read-first", "dl", "", "Profil"), ("done", "Profil ditemukan."))
    outcome, model, hooks = await command(app, script)

    assert outcome.status == "succeeded" and outcome.message == "Profil ditemukan."
    [found] = outcome.outputs
    assert found["label"] == "Profil" and "10003" in found["value"]
    assert "Bagian Perencanaan" in model.prompts[-1]
    assert "buka menu Data Pegawai" in model.prompts[0]
    assert "Pencarian pegawai ada di menu" in model.prompts[0]
    assert not any(PASSWORD in p or USERNAME in p for p in model.prompts)
    assert hooks.shots and app.reports == [] and app.deleted == []


async def test_the_model_judges_a_button_by_meaning_not_by_its_words(app):
    # Dinilai hanya membaca: tombol ditekan tanpa persetujuan; kata "Hapus" tidak menahannya.
    # Bila ternyata mengirim data, penjaga jaringan menahannya dan pemilik ditanya fungsinya.
    outcome, _, _ = await command(app, (*PROFILE, ("click", "Hapus pegawai", "", "", "baca")))
    assert outcome.status == "waiting_answer" and app.deleted == []


async def test_a_delete_waits_for_approval_and_happens_once(app):
    outcome, _, hooks = await command(app, (*PROFILE, ("click", "Hapus pegawai", "", "", "hapus")))
    assert outcome.status == "waiting_approval" and app.deleted == []
    assert "Hapus pegawai" in outcome.pending["question"] and hooks.submitted == 0

    # Disetujui: program mengulang jalannya lalu menekan tombol itu tanpa bertanya ke model
    memory = outcome.memory
    memory["approved"] = {k: outcome.pending[k] for k in ("key", "values", "target")}
    outcome, model, hooks = await command(app, DONE, memory=memory)
    assert app.deleted == ["3"] and hooks.submitted == 1, hooks.events
    assert outcome.status == "succeeded" and "SUDAH DITEKAN" in model.prompts[0]
    assert outcome.memory["pressing"] is False and outcome.memory["trail"] == []

    # Persetujuan sudah terpakai dan tombol yang sama tidak ditekan lagi
    memory = {**outcome.memory, "calls": 0}
    outcome, model, _ = await command(
        app, (*PROFILE, ("click", "Hapus pegawai", "", "", "hapus"), *DONE), memory=memory
    )
    assert app.deleted == ["3"] and live.ALREADY_SENT in model.prompts[-1]


async def test_automatic_vault_mode_still_asks_before_deleting(app):
    delete = ("click", "Hapus pegawai", "", "", "hapus")
    outcome, _, _ = await command(app, (*PROFILE, delete), auto=True)
    assert outcome.status == "waiting_approval" and app.deleted == []


async def test_learning_mode_never_presses_a_sending_button(app):
    memory = {"learn": True, "change_granted": True}
    outcome, model, _ = await command(
        app, (*PROFILE, ("click", "Hapus pegawai", "", "", "hapus"), *DONE), memory=memory
    )
    assert app.deleted == [] and live.LEARNING_NO_SEND in model.prompts[-1]
    assert outcome.status == "succeeded"


async def test_one_grant_covers_saving_but_not_deleting(app):
    app.hidden_write = True
    first, _, _ = await command(app, (*PROFILE, ("click", "Perbarui")), rules={})
    key = first.pending["key"]
    memory = {"change_granted": True, "rules": {key: "change"}}
    outcome, _, hooks = await command(app, (*PROFILE, ("click", "Perbarui"), *DONE), memory=memory)
    assert app.drafts == 1 and outcome.status == "succeeded", hooks.events

    outcome, _, _ = await command(
        app, (*PROFILE, ("click", "Hapus pegawai", "", "", "hapus")), memory={"change_granted": True}
    )
    assert outcome.status == "waiting_approval" and app.deleted == []


async def test_an_unknown_writing_button_is_asked_once(app):
    app.hidden_write = True
    outcome, _, _ = await command(app, (*PROFILE, ("click", "Perbarui")))
    assert outcome.status == "waiting_answer" and outcome.pending["kind"] == "button"
    assert app.drafts == 0 and len(outcome.pending["choices"]) == 3
    key = outcome.pending["key"]

    memory = {**outcome.memory, "rules": {key: "search"}}
    outcome, _, hooks = await command(app, (("click", "Perbarui"), *DONE), memory=memory)
    assert app.drafts == 1 and outcome.status == "succeeded", hooks.events

    # Jawaban "jangan ditekan" dan "mengubah data" dari catatan
    outcome, model, _ = await command(
        app, (*PROFILE, ("click", "Perbarui"), *DONE), rules={key: "skip"}
    )
    assert app.drafts == 1 and live.SKIPPED in model.prompts[-1]
    outcome, _, _ = await command(app, (*PROFILE, ("click", "Perbarui")), rules={key: "change"})
    assert app.drafts == 1 and outcome.status == "waiting_approval"


async def test_asks_which_record_with_numbered_choices(app):
    names = ["Lihat profil Andi Contoh", "Lihat profil Andi Contohan"]
    script = (*LOGIN, ("click", "Data Pegawai"), ("ask", "Andi yang mana?", names))
    outcome, _, hooks = await command(app, script)
    assert outcome.status == "waiting_answer" and outcome.pending["topic"] == "data"
    first, second = outcome.pending["choices"]
    assert first["no"] == 1 and "10001" in first["label"] and "10002" in second["label"]
    assert hooks.shots and outcome.memory["trail"]


async def test_secrets_are_only_for_logging_in(app):
    script = (
        *LOGIN,
        ("click", "Data Pegawai"),
        ("fill", "Cari nama pegawai", "secret", "username"),
        *DONE,
    )
    outcome, model, _ = await command(app, script)
    assert outcome.status == "succeeded" and live.NOT_LOGIN in model.prompts[-1]
    assert live.READ_FIRST in model.prompts[-1] and outcome.outputs == []


async def test_an_unlabelled_one_time_code_uses_the_authenticator_key(app):
    """Seperti SSO BKN: kolom kode tanpa keterangan SMS diisi dari kunci brankas, tanpa bertanya."""
    app.second_step = "totp"
    hooks = FakeHooks()
    model = ScriptedModel(
        *LOGIN, ("fill", "Kode verifikasi", "secret", "otp"), ("click", "Verifikasi"), *DONE
    )
    async with open_session(credentials(app, totp=True), hooks, captures=True) as browser:
        outcome = await live.work(browser, model, COMMAND, "", [])
    assert outcome.status == "succeeded" and hooks.asked_otp == 0
    assert any(app.sessions.values())


async def test_asks_the_owner_for_otp_and_for_directions_when_stuck(app):
    app.second_step = "sms"
    hooks = FakeHooks(otp=SMS_CODE)
    script = (
        *LOGIN,
        ("fill", "Kode verifikasi", "secret", "otp"),
        ("click", "Verifikasi"),
        ("fail", "Menu cetak tidak ada."),
    )
    outcome, _, _ = await command(app, script, hooks)
    assert outcome.status == "waiting_answer" and "Menu cetak" in outcome.pending["question"]
    assert hooks.asked_otp == 1 and any(app.sessions.values())

    # Buntu lagi sesudah dijawab: berhenti
    with pytest.raises(Stop) as stopped:
        await command(
            app, (("fail", "Tetap tidak ada."),), FakeHooks(otp=SMS_CODE), memory=outcome.memory
        )
    assert "Tetap tidak ada." in stopped.value.message


async def test_a_repeated_action_is_warned_then_asks_for_directions(app):
    script = (*LOGIN, *[("click", "Data Pegawai")] * 14)
    outcome, model, _ = await command(app, script)
    assert outcome.status == "waiting_answer" and "mengulang" in outcome.pending["question"]
    # Sebelum dihentikan, role diingatkan untuk mencoba cara lain
    warned = [i for i, p in enumerate(model.prompts) if "PERINGATAN: tindakan terakhir" in p]
    assert warned
    # Gambar halaman menyertai setiap langkah
    assert all(model.images)
    # Butir yang sudah ditekan tercatat, dan pilihan model tercatat
    assert outcome.memory["opened"] == ["data pegawai"]
    decisions = outcome.memory["decisions"]
    assert decisions[-1]["action"] == "click" and decisions[-1]["name"] == "Data Pegawai"


@pytest.mark.parametrize(
    ("button", "source"),
    [("Unduh profil", "download"), ("Cetak profil", "print"), ("Buka lembar", "new_tab")],
)
async def test_printed_files_are_kept_and_matched(app, button, source):
    script = (*PROFILE, ("click", button), ("done", "Berkas terlampir.", ["Budi Teladan"]))
    outcome, _, hooks = await command(app, script)

    assert outcome.status == "succeeded" and not outcome.mismatch, hooks.events
    [found] = hooks.files
    assert found["source"] == source and found["data"]
    assert hooks.checks["1"][0] == "matched", hooks.checks


async def test_a_file_of_someone_else_is_reported(app):
    script = (
        *LOGIN,
        ("click", "Data Pegawai"),
        ("click", "Lihat profil Andi Contoh"),
        ("click", "Unduh profil"),
        # Diingatkan sekali, lalu hasilnya ditandai
        ("done", "Terlampir.", ["Budi Teladan"]),
        ("done", "Terlampir.", ["Budi Teladan"]),
    )
    outcome, model, hooks = await command(app, script)

    assert outcome.status == "succeeded" and outcome.mismatch
    assert hooks.checks["1"][0] == "mismatch" and "tidak cocok" in model.prompts[-1]


SEARCH_READ = (*LOGIN, *SEARCH, ("read-first", "dl", "", "Profil"), ("done", "Ditemukan."))


async def test_a_saved_path_runs_without_the_model(app):
    first, _, _ = await command(app, SEARCH_READ)
    assert first.status == "succeeded" and first.path

    outcome, model, hooks = await command(
        app, (("done", "Ditemukan lagi."),), memory={"path": first.path}
    )
    assert outcome.status == "succeeded" and len(model.prompts) == 1, hooks.events
    assert "10003" in outcome.outputs[0]["value"] and live.PATH_DONE in model.prompts[0]
    assert outcome.path and [s["action"] for s in outcome.path] == [s["action"] for s in first.path]


async def test_a_changed_screen_falls_back_to_the_model(app):
    first, _, _ = await command(app, SEARCH_READ)
    broken = [dict(step) for step in first.path]
    # Tautan menu yang disimpan tidak ada lagi di layar
    position = next(
        i for i, s in enumerate(broken) if s["target"] and s["target"]["name"] == "Data Pegawai"
    )
    broken[position] = {
        **broken[position],
        "target": {**broken[position]["target"], "name": "Kepegawaian", "selector": "#tidak-ada"},
    }
    outcome, model, _ = await command(
        app,
        (*SEARCH, ("read-first", "dl", "", "Profil"), ("done", "Ditemukan.")),
        memory={"path": broken},
    )
    assert outcome.status == "succeeded" and "tidak cocok" in model.prompts[0]
    assert any(s["target"]["name"] == "Data Pegawai" for s in outcome.path)


async def test_a_path_still_asks_before_changing_data(app):
    script = (*PROFILE, ("click", "Hapus pegawai", "", "", "hapus"))
    waiting, _, _ = await command(app, script)
    memory = waiting.memory
    memory["approved"] = {k: waiting.pending[k] for k in ("key", "values", "target")}
    first, _, _ = await command(app, DONE, memory=memory)
    assert app.deleted == ["3"] and first.path[-1]["target"]["name"] == "Hapus pegawai"

    app.deleted.clear()
    again, model, _ = await command(app, (), memory={"path": first.path})
    assert again.status == "waiting_approval" and app.deleted == [] and model.prompts == []
    memory = again.memory
    memory["approved"] = {k: again.pending[k] for k in ("key", "values", "target")}
    done, _, hooks = await command(app, DONE, memory=memory)
    assert done.status == "succeeded" and app.deleted == ["3"], hooks.events


async def test_a_data_question_is_never_turned_into_a_path(app):
    names = ["Lihat profil Andi Contoh", "Lihat profil Andi Contohan"]
    script = (*LOGIN, ("click", "Data Pegawai"), ("ask", "Andi yang mana?", names))
    waiting, _, _ = await command(app, script)
    outcome, _, _ = await command(app, DONE, memory=waiting.memory)
    assert outcome.status == "succeeded" and outcome.path is None


async def test_wrong_password_stops_after_two_attempts(app):
    model = ScriptedModel(*LOGIN, *LOGIN, *LOGIN)
    creds = credentials(app, password="sandi-yang-salah")
    with pytest.raises(Stop) as stopped:
        async with open_session(creds, FakeHooks(), captures=True) as browser:
            await live.work(browser, model, COMMAND, "", [])
    assert stopped.value.login_failed and app.login_attempts == 2


async def test_captcha_is_not_passed(app):
    app.captcha = True
    with pytest.raises(Stop, match="CAPTCHA"):
        await command(app, LOGIN)
    assert app.login_attempts == 0


async def test_a_passive_recaptcha_badge_is_not_a_captcha(app):
    """reCAPTCHA v3 (badge di pojok) tidak meminta apa pun; masuk tetap dilanjutkan."""
    app.captcha_badge = True
    outcome, _, _ = await command(app, (*LOGIN, *DONE))
    assert outcome.status == "succeeded" and app.login_attempts == 1


async def test_a_button_that_appears_on_hover_is_found(app):
    """Seperti ASN Digital: Login berupa div yang baru tampil saat kursor di bagian utama."""
    app.hover_gate = True
    script = (("hover-text", "Selamat datang"), ("click-name", "Login"), *LOGIN, *DONE)
    outcome, model, hooks = await command(app, script)
    assert outcome.status == "succeeded" and app.login_attempts == 1, outcome
    # Sebelum kursor diarahkan, tombol Login belum terlihat oleh model
    assert '"Login"' not in model.prompts[0] and '"Login"' in model.prompts[1]
    # Tombol yang baru muncul disebut, agar model tidak mengarahkan kursor lagi
    assert 'muncul: "Login"' in model.prompts[1]
    assert "Arahkan kursor ke Selamat datang" in [e[0] for e in hooks.events]


async def test_a_hover_menu_that_is_still_loading_is_awaited(app):
    """Layar pemuat: hover pertama belum memunculkan apa-apa, jadi kursor diarahkan lagi."""
    app.hover_gate = True
    app.hover_delay_ms = 3000
    script = (("hover-text", "Selamat datang"), ("click-name", "Login"), *LOGIN, *DONE)
    outcome, model, _ = await command(app, script)
    assert outcome.status == "succeeded" and app.login_attempts == 1, outcome
    assert 'muncul: "Login"' in model.prompts[1]


async def test_a_hover_that_shows_nothing_is_reported(app, monkeypatch):
    from app.services.browser import live

    monkeypatch.setattr(live, "HOVER_WAIT_SECONDS", 1)
    app.hover_gate = True
    app.hover_delay_ms = 60000
    script = (("hover-text", "Selamat datang"), *DONE)
    outcome, model, _ = await command(app, script)
    assert "tidak ada yang muncul; halaman mungkin masih memuat" in model.prompts[1]


async def test_a_missing_number_reads_the_whole_page(app):
    """Halaman tanpa bagian bertanda main tetap bisa dibaca, bukan ditolak."""
    script = (*LOGIN, ("read-page", "Isi beranda"), ("done", "Sudah dibaca"))
    outcome, model, _ = await command(app, script)
    assert outcome.status == "succeeded", outcome
    assert any("Selamat datang" in o["value"] for o in outcome.outputs)
    assert "DITOLAK" not in model.prompts[-1]


async def test_reading_a_heading_reads_the_whole_page(app):
    """Membaca judul (mis. "Riwayat Pendidikan") menghasilkan isi halaman, bukan judul saja."""
    script = (*LOGIN, ("read-first", "h1", "", "Beranda"), ("done", "Sudah dibaca"))
    outcome, _, _ = await command(app, script)
    assert outcome.status == "succeeded", outcome
    assert any("Selamat datang" in o["value"] for o in outcome.outputs), outcome.outputs


async def test_a_part_of_a_name_points_to_the_link(app):
    """Model menyebut sebagian tulisan tautan tanpa nomornya."""
    script = (*LOGIN, ("click-name", "Laporan"), ("read-page", "Isi"), ("done", "Sudah dibuka"))
    outcome, model, hooks = await command(app, script)
    assert outcome.status == "succeeded", outcome
    assert "DITOLAK" not in model.prompts[-1]
    assert any("Laporan Harian" in e[0] for e in hooks.events)


async def test_a_link_to_another_site_is_refused_without_stopping(app):
    """Salah pilih tautan ke situs lain cukup ditolak; role mencari jalan lain."""
    app.hover_gate = True
    script = (
        ("click", "Majalah Digital"),
        ("hover-text", "Selamat datang"),
        ("click", "Login"),
        *LOGIN,
        *DONE,
    )
    outcome, model, _ = await command(app, script)
    assert '"Majalah Digital" (situs lain, tidak dibuka)' in model.prompts[0]
    assert "DITOLAK: Tautan itu menuju situs lain (http://majalah.invalid)" in model.prompts[1]
    assert outcome.status == "succeeded" and app.login_attempts == 1, outcome


async def test_password_only_goes_into_a_password_field(app):
    script = (("fill", "Username", "secret", "password"), *DONE)
    outcome, model, _ = await command(app, script)
    assert outcome.status == "succeeded"
    assert "Password hanya diisikan ke kolom password." in model.prompts[-1]


async def test_a_single_page_app_is_awaited_and_a_rejection_is_reported(app):
    """Aplikasi satu halaman: jawaban server datang sesudah klik, tanpa memuat ulang."""
    app.single_page = True
    form = (
        *LOGIN,
        ("click", "Laporan Harian"),
        ("click", "Tambah laporan"),
        ("fill", "Tanggal", "text", "2026-12-01"),
        ("fill", "Uraian kegiatan", "text", "Rapat"),
        ("click", "Kirim laporan", "", "", "ubah"),
    )
    waiting, _, _ = await command(app, form)
    assert waiting.status == "waiting_approval" and app.reports == []
    assert {"label": "Uraian kegiatan", "value": "Rapat"} in waiting.pending["values"]
    memory = waiting.memory
    memory["approved"] = {k: waiting.pending[k] for k in ("key", "values", "target")}

    app.reject = True
    with pytest.raises(Stop, match="menolak") as stopped:
        await command(app, DONE, memory={**memory})
    assert app.reports == []
    # Riwayat role ikut dibawa agar tersimpan di putaran yang gagal
    assert stopped.value.memory["history"]


async def test_other_internal_addresses_cannot_be_reached_at_all(app):
    """Bukti bahwa lalu lintas localhost pun lewat perantara yang memeriksa alamat."""
    with MockApp() as other:
        async with open_session(credentials(app), FakeHooks()) as browser:
            await browser.goto()
            await browser.page.evaluate(
                "url => fetch(url, {mode: 'no-cors'}).catch(() => null)", f"{other.url}/masuk"
            )
            await asyncio.sleep(0.5)
        assert app.requests >= 1 and other.requests == 0


async def test_an_unreachable_app_is_tried_three_times_then_reported(app, monkeypatch, caplog):
    import socket
    from dataclasses import replace

    from app.services.browser import session as browser_session

    monkeypatch.setattr(browser_session, "GOTO_WAITS", (0, 0))
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    closed = f"http://127.0.0.1:{port}"
    creds = replace(credentials(app), url=f"{closed}/masuk", origins=frozenset({closed}))
    with caplog.at_level("WARNING", logger="mbuti.browser"):
        async with open_session(creds, FakeHooks()) as browser:
            with pytest.raises(Stop, match="tidak bisa dibuka"):
                await browser.goto()
    failures = [r.getMessage() for r in caplog.records if "Gagal membuka" in r.getMessage()]
    # Sebabnya tercatat untuk tiap percobaan
    assert len(failures) == 3
    assert f"127.0.0.1:{port}" in failures[0]


async def test_an_unknown_host_name_is_reported_as_such(app, monkeypatch):
    from dataclasses import replace

    from app.services.browser import session as browser_session

    monkeypatch.setattr(browser_session, "GOTO_WAITS", (0, 0))
    unknown = "https://tidak-ada.invalid"
    creds = replace(credentials(app), url=f"{unknown}/masuk", origins=frozenset({unknown}))
    async with open_session(creds, FakeHooks()) as browser:
        with pytest.raises(Stop, match="tidak ditemukan di jaringan"):
            await browser.goto()


@pytest.mark.parametrize(
    ("grant", "ready"), [("refresh_token", True), ("client_credentials", False)]
)
async def test_only_login_token_requests_pass_the_gate(app, grant, ready):
    """Sesi tersimpan: aplikasi SSO memperpanjang tokennya dulu sebelum halaman tampil."""
    async with open_session(credentials(app), FakeHooks()) as browser:
        await browser.page.goto(f"{app.url}/sso?grant={grant}")
        await asyncio.sleep(1)
        text = await browser.page.inner_text("#isi")
        assert (text == "Halaman siap") is ready
        assert browser.gate.blocked_writes == (0 if ready else 1)
    assert app.token_grants == ([grant] if ready else [])


@pytest.mark.parametrize(
    ("body", "result"),
    [
        ('{"refresh_token": "abc"}', "Halaman siap"),
        ('{"refresh_token": "abc", "nama": "Budi"}', "Anda dikeluarkan"),
    ],
)
async def test_an_app_session_refresh_passes_only_with_a_bare_token(app, body, result):
    """Seperti ASN Digital: sesudah masuk, sesi aplikasi diperbarui lewat PUT /api/refresh."""
    from urllib.parse import quote

    async with open_session(credentials(app), FakeHooks()) as browser:
        await browser.page.goto(f"{app.url}/sso?refresh={quote(body)}")
        await asyncio.sleep(1)
        assert await browser.page.inner_text("#isi") == result
    # Isi yang membawa data lain tidak pernah sampai ke aplikasi
    assert app.refreshes == ([body] if result == "Halaman siap" else [])


async def test_pages_outside_the_registered_address_are_not_opened(app):
    with MockApp() as other:
        async with open_session(credentials(app), FakeHooks()) as browser:
            await browser.goto()
            await browser.page.evaluate("url => { location.href = url }", f"{other.url}/masuk")
            await asyncio.sleep(1)
            with pytest.raises(Stop, match="di luar alamat") as stopped:
                browser.check_page()
    # Alamat yang ditahan disebut, agar pemilik tahu apa yang perlu ditambahkan ke brankas
    assert other.url.rstrip("/") in str(stopped.value)


@pytest.mark.parametrize(
    "closer",
    [
        '<script>document.onkeydown = e => { if (e.key === "Escape") o.remove(); };</script>',
        "<script>o.onclick = () => o.remove();</script>",
    ],
)
async def test_a_covering_window_is_closed_before_the_click(app, closer):
    html = (
        '<button id="b" onclick="document.title=\'ditekan\'">Butir daftar</button>'
        '<div id="o" style="position:fixed;inset:0;background:#000"></div>' + closer
    )
    async with open_session(credentials(app), FakeHooks()) as browser:
        await browser.page.goto(f"{app.url}/beranda")
        await browser.page.set_content(html)
        observation = await browser.observe()
        element = next(e for e in observation["elements"] if e["name"] == "Butir daftar")
        await browser.click(element)
        assert await browser.page.title() == "ditekan"


async def test_text_that_appears_after_a_click_is_remembered_for_reading(app):
    html = (
        '<button onclick="d.hidden = false">Butir daftar</button><p>Tahun Lulus 2010</p>'
        '<div id="d" hidden>Detail Pendidikan - S-1<br>Nomor Ijazah 0045/ABC/2010<br>'
        "Tahun Lulus 2010</div>"
    )
    async with open_session(credentials(app), FakeHooks()) as browser:
        await browser.page.goto(f"{app.url}/beranda")
        await browser.page.set_content(html)
        observation = await browser.observe()
        element = next(e for e in observation["elements"] if e["name"] == "Butir daftar")
        await browser.click(element)
        # Baris yang kebetulan sama dengan teks di bawahnya (Tahun Lulus 2010) tetap ikut
        assert browser.appeared == (
            "Detail Pendidikan - S-1\nNomor Ijazah 0045/ABC/2010\nTahun Lulus 2010"
        )


async def test_a_source_written_by_the_owner_is_read_but_others_are_not(app, monkeypatch):
    sheet = "https://docs.google.com/spreadsheets/d/abc/edit"

    async def fetch(url, hosts):
        if "docs.google.com" not in hosts:
            raise live.sources.SourceError("tidak tertulis")
        return "Kegiatan: Rapat koordinasi"

    monkeypatch.setattr(live.sources, "fetch", fetch)
    outcome, model, _ = await command(
        app,
        (("fetch", sheet.replace("edit", "export?format=csv")), ("done", "Rapat koordinasi")),
        text=f"Isi kegiatan dari {sheet}",
    )
    assert outcome.status == "succeeded" and "Rapat koordinasi" in model.prompts[-1]
    assert any("Rapat koordinasi" in o["value"] for o in outcome.memory["outputs"])

    outcome, model, _ = await command(app, (("fetch", sheet), ("done", "-")))
    assert "tidak tertulis" in model.prompts[-1]


async def test_saved_needs_writing_from_the_screen_after_the_press(app):
    app.hidden_write = True
    first, _, _ = await command(app, (*PROFILE, ("click", "Perbarui")), rules={})
    memory = {"change_granted": True, "rules": {first.pending["key"]: "change"}}
    claim = ("done", "Data pegawai sudah disimpan.")
    script = (*PROFILE, ("click", "Perbarui"), claim, ("read-page", "Profil"), claim)
    outcome, model, hooks = await command(app, script, memory=memory)
    assert app.drafts == 1 and outcome.status == "succeeded", hooks.events
    prompts = "\n".join(model.prompts)
    # Aplikasi tiruan tidak menampilkan pesan: klaim pertama ditolak sampai ada yang dibaca
    assert live.NO_NOTICE in prompts and live.UNCONFIRMED in prompts
