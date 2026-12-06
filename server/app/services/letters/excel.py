"""Tabel Markdown di hasil sebuah langkah menjadi berkas Excel."""

import io
import re

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
MAX_SHEET_NAME = 31
MAX_COLUMN_WIDTH = 60


def _cells(line: str) -> list[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def tables_from_text(text: str) -> list[list[list[str]]]:
    """Tiap tabel Markdown (baris judul, pemisah, lalu isi) sebagai daftar baris sel."""
    tables: list[list[list[str]]] = []
    lines = (text or "").splitlines()
    index = 0
    while index < len(lines) - 1:
        head, divider = lines[index], lines[index + 1]
        if "|" in head and SEPARATOR.match(divider) and "|" in divider:
            rows = [_cells(head)]
            index += 2
            while index < len(lines) and "|" in lines[index] and lines[index].strip():
                rows.append(_cells(lines[index]))
                index += 1
            tables.append(rows)
        else:
            index += 1
    return tables


def workbook(title: str, tables: list[list[list[str]]]) -> bytes:
    """Satu lembar per tabel; judul kolom ditebalkan dan dibekukan, lebar kolom menyesuaikan isi."""
    book = Workbook()
    book.remove(book.active)
    for number, rows in enumerate(tables, start=1):
        name = (title if len(tables) == 1 else f"{title} {number}")
        name = re.sub(r"[\[\]:*?/\\]", " ", name).strip()[:MAX_SHEET_NAME] or f"Tabel {number}"
        sheet = book.create_sheet(name)
        for row in rows:
            sheet.append(row)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="5B3FD6")
            cell.alignment = Alignment(vertical="center", wrap_text=True)
        sheet.freeze_panes = "A2"
        for column in range(1, max(len(row) for row in rows) + 1):
            width = max(len(row[column - 1]) if column <= len(row) else 0 for row in rows)
            sheet.column_dimensions[get_column_letter(column)].width = min(
                max(width + 2, 10), MAX_COLUMN_WIDTH
            )
    out = io.BytesIO()
    book.save(out)
    return out.getvalue()
