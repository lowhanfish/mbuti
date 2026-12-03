"""Pemeriksaan angka oleh program atas SPJ fiktif eksperimen (`eksperimen/spj/berkas_v2`)."""

from pathlib import Path

import pytest

from app.services.checks.angka import check_pages, money, parse_date, read_pdf_pages

BERKAS = Path(__file__).resolve().parents[3] / "eksperimen" / "spj" / "berkas_v2"


def hasil(nomor: int) -> str:
    return check_pages(read_pdf_pages((BERKAS / f"SPJ-{nomor:02d}.pdf").read_bytes()))


@pytest.mark.parametrize("nomor", [1, 7, 10])
def test_clean_bundles_have_no_arithmetic_problems(nomor):
    assert hasil(nomor).startswith("Tidak ada selisih angka, tanggal, atau nomor ganda.")
    assert "SELISIH/MASALAH" not in hasil(nomor)


def test_row_arithmetic_and_cross_document_amounts():
    text = hasil(2)
    assert "15 x 45.000 = Rp675.000, tertulis Rp765.000" in text
    assert "Kuitansi Rp3.645.000; Rincian biaya Rp3.735.000" in text
    assert "Kuitansi Rp3.020.000; Rincian biaya Rp3.200.000" in hasil(6)


def test_dates_outside_the_period_are_found():
    assert "NT-0512 bertanggal 2026-05-27" in hasil(4)
    assert "NT-0904 bertanggal 2026-07-01" in hasil(8)


def test_duplicate_receipts_and_double_billing():
    assert "NT-0455 muncul 2 kali" in hasil(3)
    assert "NT-1001 dibebankan pada 2 baris rincian" in hasil(9)


def test_stamp_is_reported_as_a_fact_not_a_verdict():
    assert "di atas Rp5.000.000); tulisan meterai pada kuitansi tidak ada" in hasil(8)


def test_text_without_the_expected_documents_gives_nothing():
    assert check_pages(["Surat biasa tanpa angka", "Halaman kedua"]) is None
    assert check_pages([]) is None


def test_small_helpers():
    assert money("1.234.567") == 1_234_567
    assert str(parse_date("terima 4 Maret 2026 di")) == "2026-03-04"
    assert parse_date("31 Februari 2026") is None and parse_date("tidak ada") is None


def test_completeness_and_limits():
    assert "tidak ada SPPD" in hasil(5)
    assert "Rp7.080.000 di atas Rp5.000.000 tanpa meterai" in hasil(8)
    # Bukti yang dibebankan dua kali tidak dihitung dua kali sebagai konsumsi
    assert "Batas: konsumsi" not in hasil(9)
    for nomor in (1, 7, 10):
        assert "Kelengkapan" not in hasil(nomor) and "Batas" not in hasil(nomor)


def test_duplicate_attachment_is_not_also_reported_as_a_false_amount_gap():
    # SPJ 03 melampirkan dan membebankan NT-0455 dua kali: ganda, tanpa selisih semu
    text = hasil(3)
    assert "NT-0455 muncul 2 kali" in text
    assert "Bukti NT-0455: nota" not in text
    # SPJ 09: satu nota dibebankan dua kali tetap memunculkan selisih nota lawan rincian
    assert "Bukti NT-1001: nota Rp320.000, pada rincian Rp640.000" in hasil(9)
