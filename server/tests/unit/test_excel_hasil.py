import io

from openpyxl import load_workbook

from app.services.letters import excel

TABLE = """Berikut hasilnya.

| Jenjang | Nomor Ijazah | Tahun |
|---|---|---|
| S-2 | MTE.14/13/SA/13 | 2014 |
| SD | 23 Dd 0002053 | 1998 |

Dibaca dari aplikasi:
Teks mentah | tanpa tabel
"""


def test_a_markdown_table_becomes_a_sheet_with_a_bold_header():
    tables = excel.tables_from_text(TABLE)
    assert tables == [
        [
            ["Jenjang", "Nomor Ijazah", "Tahun"],
            ["S-2", "MTE.14/13/SA/13", "2014"],
            ["SD", "23 Dd 0002053", "1998"],
        ]
    ]
    book = load_workbook(io.BytesIO(excel.workbook("Riwayat: pendidikan", tables)))
    sheet = book.active
    assert sheet.title == "Riwayat  pendidikan"
    assert [c.value for c in sheet[3]] == ["SD", "23 Dd 0002053", "1998"]
    assert sheet["A1"].font.bold and sheet.freeze_panes == "A2"


def test_text_without_a_table_gives_no_sheet():
    assert excel.tables_from_text("Tidak ada tabel | di sini\nbaris biasa") == []
