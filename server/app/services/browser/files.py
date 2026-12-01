"""
Berkas yang keluar dari aplikasi (E4f): dikenali dari isinya, lalu nama dan nomor identitas di
dalamnya dicocokkan dengan permintaan. Program yang mencocokkan, bukan model.
"""

import csv
import io
import re
import zipfile
from dataclasses import dataclass
from pathlib import PurePosixPath

from openpyxl import load_workbook

from app.services.knowledge.extract import extract_sections

MAX_FILES = 5
MAX_BYTES = 15 * 1024 * 1024
TEXT_LIMIT = 20_000
MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".csv": "text/csv",
    ".txt": "text/plain",
    ".png": "image/png",
    ".jpg": "image/jpeg",
}
MAGIC = ((b"%PDF-", ".pdf"), (b"\x89PNG\r\n\x1a\n", ".png"), (b"\xff\xd8\xff", ".jpg"))
# Nomor 5 angka atau lebih; boleh berjarak satu spasi (mis. NIP). Tanggal dan nominal tidak ikut
NUMBER = re.compile(r"(?<![\w./-])\d(?: ?\d){4,}(?![\w/-]|\.\d)")

MATCHED, MISMATCH, UNCHECKED = "matched", "mismatch", "unchecked"


@dataclass
class Received:
    """Satu berkas dari peramban. `source`: download, new_tab, atau print."""

    name: str
    data: bytes
    source: str


def detect(name: str, data: bytes) -> str | None:
    """Ekstensi menurut isinya, atau None bila jenisnya tidak diterima."""
    if not data or len(data) > MAX_BYTES:
        return None
    for magic, extension in MAGIC:
        if data.startswith(magic):
            return extension
    if data.startswith(b"PK\x03\x04"):
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = set(archive.namelist())
        except zipfile.BadZipFile:
            return None
        if "word/document.xml" in names:
            return ".docx"
        return ".xlsx" if "xl/workbook.xml" in names else None
    suffix = PurePosixPath(name).suffix.lower()
    if suffix in (".csv", ".txt") and b"\x00" not in data:
        try:
            data.decode("utf-8-sig")
        except UnicodeDecodeError:
            return None
        return suffix
    return None


def safe_name(name: str, extension: str) -> str:
    base = PurePosixPath(name.replace("\\", "/")).name
    stem = re.sub(r"[^\w .()-]+", " ", PurePosixPath(base).stem, flags=re.UNICODE).strip(" .")
    return f"{' '.join(stem.split())[:120] or 'berkas'}{extension}"


def extract_text(extension: str, data: bytes) -> str:
    """Tulisan di dalam berkas; kosong bila tidak bisa dibaca (mis. gambar atau pindaian)."""
    try:
        if extension in (".png", ".jpg"):
            return ""
        if extension == ".xlsx":
            book = load_workbook(io.BytesIO(data), read_only=True, data_only=True)
            lines = [
                " ".join(str(cell) for cell in row if cell is not None)
                for sheet in book.worksheets
                for row in sheet.iter_rows(values_only=True, max_row=2000)
            ]
            return "\n".join(lines)[:TEXT_LIMIT]
        if extension == ".csv":
            rows = csv.reader(io.StringIO(data.decode("utf-8-sig")))
            return "\n".join(" ".join(row) for row in rows)[:TEXT_LIMIT]
        if extension == ".txt":
            return data.decode("utf-8-sig")[:TEXT_LIMIT]
        sections = extract_sections(extension.lstrip("."), data)
        return "\n".join(section.text for section in sections)[:TEXT_LIMIT]
    except Exception:
        # Berkas rusak atau bersandi tidak boleh menggagalkan putaran
        return ""


def _plain(text: str) -> str:
    return " ".join(text.casefold().split())


def mentions(text: str, term: str) -> bool:
    """Nomor boleh berjarak spasi; nama harus utuh, jadi "Andi" tidak cocok dengan "Andika"."""
    digits = term.replace(" ", "")
    if digits.isdigit():
        pattern = r"(?<!\d)" + r"[  ]?".join(digits) + r"(?!\d)"
        return re.search(pattern, text) is not None
    words = r"\s+".join(re.escape(word) for word in _plain(term).split())
    return re.search(rf"(?<!\w){words}(?!\w)", _plain(text)) is not None


def wanted_terms(request: str, expected: list[str], seen: str) -> list[str]:
    """
    Yang harus ada di berkas: semua nomor pada permintaan, ditambah istilah dari role yang
    memang muncul di permintaan atau di layar.
    """
    terms = [match.group().replace(" ", "") for match in NUMBER.finditer(request)]
    known = f"{request}\n{seen}"
    for item in expected[:10]:
        term = " ".join(str(item).split())[:100]
        if len(term) >= 3 and mentions(known, term):
            terms.append(term)
    return list(dict.fromkeys(terms))


def check(text: str, terms: list[str]) -> tuple[str, str]:
    if not text.strip():
        return UNCHECKED, "Berkas ini tidak memuat tulisan yang bisa dibaca."
    if not terms:
        return UNCHECKED, "Permintaan tidak menyebut nama atau nomor yang bisa dicocokkan."
    missing = [term for term in terms if not mentions(text, term)]
    if missing:
        return MISMATCH, f"Tidak ditemukan di berkas: {', '.join(missing)}."[:500]
    return MATCHED, f"Ditemukan di berkas: {', '.join(terms)}."[:500]
