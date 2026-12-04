"""Hasil role dirapikan untuk WhatsApp: isian per baris, tanpa Markdown dan penanda sumber."""

from app.services.wa import tampilan


def test_field_template_output_becomes_one_field_per_block():
    text = "Jenis Materi: Caption | Ringkasan: | Isi: Halo UMKM [1]. | CTA: DM kami [2][3]."
    assert tampilan.tidy(text) == "*Jenis Materi*\nCaption\n\n*Isi*\nHalo UMKM.\n\n*CTA*\nDM kami."


def test_markdown_becomes_whatsapp_text():
    text = "## Ringkasan\n**Penting** [1]\n- satu\n| A | B |\n|---|---|\n[situs](https://contoh.id)"
    assert tampilan.tidy(text) == "*Ringkasan*\n*Penting*\n• satu\nA · B\nsitus (https://contoh.id)"


def test_plain_text_and_hashtags_are_kept():
    assert tampilan.tidy("Halo | dunia #UMKM") == "Halo | dunia #UMKM"
    assert "#SETUJU-K004" in tampilan.choices("K004") and tampilan.choices("K004").count("\n") == 2


def test_role_text_becomes_report_blocks_without_changing_the_words():
    text = (
        "## Ringkasan\nDraf ini **siap** [1].\nBaris kedua.\n\n- satu\n- dua\n\n"
        "| Kolom | Nilai |\n|---|---|\n| a | b |"
    )
    assert tampilan.blocks(text) == [
        {"type": "heading", "text": "Ringkasan"},
        {"type": "paragraph", "text": "Draf ini siap. Baris kedua."},
        {"type": "list", "text": "", "items": ["satu", "dua"]},
        {"type": "table", "rows": [["Kolom", "Nilai"], ["a", "b"]]},
    ]
    assert tampilan.blocks("Judul: Caption | Isi: Layanan AI | Tagar: ") == [
        {"type": "heading", "text": "Judul"},
        {"type": "paragraph", "text": "Caption"},
        {"type": "heading", "text": "Isi"},
        {"type": "paragraph", "text": "Layanan AI"},
    ]
