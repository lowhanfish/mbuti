"""Rencana isian disusun sebelum masuk, ditampilkan bersama izin, dan diikuti saat bekerja."""

from types import SimpleNamespace

from app.services.browser import accounts, runner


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
