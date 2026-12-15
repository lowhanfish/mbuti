"""Rencana isian disusun sebelum masuk, ditampilkan bersama izin, dan diikuti saat bekerja."""

from types import SimpleNamespace

from app.services.browser import accounts, live, runner


def test_the_plan_is_shown_with_the_access_question():
    run = SimpleNamespace(
        inputs={accounts.PLAN: "1. (Uji Coba) Rapat 07:30-12:00 (usulan: 1 laporan)"},
        status="",
        pending=None,
        message="",
        claimed_at=None,
    )
    account, task = SimpleNamespace(name="e-Kinerja"), SimpleNamespace(title="Isi kinerja")
    question = accounts.ask_access(run, account, task)
    assert "Rencana saya:" in question and "(usulan: 1 laporan)" in question
    assert "Balas ya, atau tulis koreksi Anda." in question
    assert run.pending["kind"] == "access"


def test_without_a_plan_the_question_is_as_before():
    run = SimpleNamespace(inputs={}, status="", pending=None, message="", claimed_at=None)
    question = accounts.ask_access(run, SimpleNamespace(name="A"), SimpleNamespace(title="T"))
    assert "Rencana saya" not in question and "Balas ya, atau" not in question


def test_the_approved_plan_follows_the_command():
    assert runner.with_plan("Isi e-Kinerja.", "1. Rapat") == (
        "Isi e-Kinerja.\nRencana yang disetujui pemilik (ikuti):\n1. Rapat"
    )
    assert runner.with_plan("Isi e-Kinerja.", None) == "Isi e-Kinerja."


def test_the_working_prompt_names_todays_date():
    session = SimpleNamespace(creds=SimpleNamespace(totp=None), redact=lambda text: text)
    observation = {"url": "", "title": "", "text": "", "elements": [], "readables": []}
    prompt = live.user_prompt(
        session, observation, "Isi kegiatan hari ini.", "", [], [], [], today="14 Desember 2026"
    )
    assert "Hari ini: 14 Desember 2026." in prompt


def test_read_only_access_does_not_offer_to_save():
    run = SimpleNamespace(inputs={accounts.PLAN: "Baca daftar", accounts.READ_ONLY: True})

    question = accounts.ask_access(run, SimpleNamespace(name="A"), SimpleNamespace(title="T"))

    assert "hanya membaca" in question and "menyimpan isian" not in question
