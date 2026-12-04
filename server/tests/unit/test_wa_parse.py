"""Membaca maksud pesan pemilik: yang tidak jelas tidak pernah dianggap setuju."""

import pytest

from app.services.wa import parse
from app.services.wa.phone import InvalidPhone, normalize


@pytest.mark.parametrize(
    ("text", "kind", "decision", "code"),
    [
        ("#SETUJU-K014", "decision", "approved", "K014"),
        ("#setuju k014", "decision", "approved", "K014"),
        ("oke, saya setuju K014", "decision", "approved", "K014"),
        ("siap, lanjutkan", "decision", "approved", None),
        ("#TOLAK-K014 data tidak benar", "decision", "rejected", "K014"),
        ("tolak saja K014, datanya tidak benar", "decision", "rejected", "K014"),
        ("perbaiki paragraf dua K014", "decision", "revise", "K014"),
        ("#REVISI-K014 judul kurang jelas", "decision", "revise", "K014"),
        ("kerjakan semuanya, saya lihat di akhir K020", "delegate", None, "K020"),
        ("#SERAHKAN-K020", "delegate", None, "K020"),
        ("#LIHAT-K003", "view", None, "K003"),
        ("coba kirimkan dulu hasilnya saya mau lihat", "view", None, None),
        ("bisa kirim filenya K004?", "view", None, "K004"),
        ("Coba lihat K004", "view", None, "K004"),
    ],
)
def test_clear_messages(text, kind, decision, code):
    intent = parse.read(text)
    assert (intent.kind, intent.decision, intent.code) == (kind, decision, code)


@pytest.mark.parametrize(
    ("text", "wanted"),
    [
        ("Coba generate dulu dalam bentuk pdf baru kirimkan ke saya", "pdf"),
        ("coba konversi ini ke PDF K004", "pdf"),
        ("#LIHAT-K003 pdf", "pdf"),
        ("kirim versi word-nya", "docx"),
        ("minta excelnya dong", "xlsx"),
    ],
)
def test_asking_for_a_file_form_is_a_view(text, wanted):
    intent = parse.read(text)
    assert (intent.kind, intent.wanted) == ("view", wanted)
    assert parse.read("coba kirimkan dulu hasilnya").wanted is None


@pytest.mark.parametrize(
    "text",
    [
        "setuju tapi ganti tanggalnya",
        "oke kecuali paragraf tiga",
        "apakah ini sudah benar?",
        "kenapa tanggalnya begini",
        "tidak setuju K014 karena salah",
        "setuju K014 dan K015",
        "#SETUJU-K014 #TOLAK-K015",
        "#SETUJU-K014 #TOLAK-K014",
        "hmm",
        "nanti saya lihat dulu",
        "nanti saya lihat dulu K004",
        "kirim hasilnya lalu saya setuju K003",
        "",
    ],
)
def test_ambiguous_messages_are_never_a_decision(text):
    assert parse.read(text).kind == "unknown"


def test_note_follows_the_tag():
    intent = parse.read("#REVISI-K014 judul kurang jelas, tambahkan tanggal")
    assert intent.note == "judul kurang jelas, tambahkan tanggal"


def test_phone_normalisation(monkeypatch):
    assert normalize("0812-3456-7890") == "6281234567890"
    assert normalize("+62 812 3456 7890") == "6281234567890"
    assert normalize("6281234567890@s.whatsapp.net") == "6281234567890"
    assert normalize("0062812345678") == "62812345678"
    with pytest.raises(InvalidPhone):
        normalize("123")


def test_tag_code_decides_and_other_codes_stay_in_the_reason():
    # Baris pilihan yang tersalin dari pesan MBUTI, dengan alasan yang menyebut kode lain
    intent = parse.read("Tolak: #TOLAK-K003 karena kita sudah memiliki K004")
    assert (intent.decision, intent.code, intent.note) == (
        "rejected",
        "K003",
        "karena kita sudah memiliki K004",
    )
    # Persetujuan yang menyebut dua kode tetap ditanyakan
    assert parse.read("#SETUJU K003 K004").kind == "unknown"
    assert parse.read("#SETUJU-K003 #TOLAK-K004").kind == "unknown"
