"""Mengenali berkas dari aplikasi dan mencocokkan nama serta nomornya (E4f)."""

from app.services.browser import files


def test_types_are_recognised_by_content():
    assert files.detect("apa.exe", b"%PDF-1.7 ...") == ".pdf"
    assert files.detect("data.csv", b"a,b\n1,2\n") == ".csv"
    assert files.detect("data.pdf", b"MZ\x00\x01") is None
    assert files.detect("halaman.html", b"<html></html>") is None
    assert files.detect("data.csv", b"\x00\x01") is None and files.detect("a.pdf", b"") is None
    assert files.safe_name("../../etc/pa<ss>wd.txt", ".csv") == "pa ss wd.csv"


def test_terms_come_from_the_request_or_the_screen():
    command = "Cetak profil Budi Teladan NIP 19800101 200501 1 001 tanggal 2026-12-01, Rp 50.000"
    terms = files.wanted_terms(command, ["Budi Teladan", "Orang Karangan"], "")
    assert terms == ["198001012005011001", "Budi Teladan"]
    assert files.wanted_terms("Cetak profilnya", ["10003"], "Nomor 10003") == ["10003"]


def test_names_and_numbers_must_match_whole():
    text = "Nama: Budi   Teladan\nNIP: 19800101 200501 1 001"
    assert files.check(text, ["budi teladan", "198001012005011001"])[0] == files.MATCHED
    status, detail = files.check("Nama: Andi Contohan, 100021", ["Andi Contoh", "10002"])
    assert status == files.MISMATCH and "Andi Contoh" in detail and "10002" in detail
    assert files.check("", ["Budi"])[0] == files.UNCHECKED
    assert files.check("ada tulisan", [])[0] == files.UNCHECKED
