"""
Merapikan teks untuk dibaca di WhatsApp. WhatsApp tidak membaca Markdown: tebal memakai *teks*,
miring _teks_, dan tabel atau pemisah "|" menjadi satu paragraf yang menumpuk.
"""

import re

# Penanda sumber dari role ([1], [2][3]) berguna di aplikasi, tidak di WhatsApp
CITATION = re.compile(r"\s*(?:\[\d+\])+")
# "Label: isi | Label: isi" seperti keluaran role yang mengikuti templat isian
FIELD = re.compile(r"^([A-Z0-9][^:|\n]{0,60}):\s*(.*)$", re.DOTALL)
HEADING = re.compile(r"^#{1,6}\s+(.+)$")
BULLET = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}")
LINK = re.compile(r"\[([^\]]+)\]\((https?://[^)\s]+)\)")


def notice(title: str, *blocks: list[str]) -> str:
    """Pesan sistem: judul tebal, lalu bagian-bagian berjarak. Bagian kosong dibuang."""
    parts = ["\n".join(line for line in block if line) for block in blocks]
    return "\n\n".join([f"*[MBUTI] {title}*", *(p for p in parts if p)])


def field(label: str, value: str) -> str:
    return f"*{label}:* {value}" if value else ""


def choices(code: str) -> str:
    return "\n".join(
        [
            f"• Setuju: #SETUJU-{code}",
            f"• Revisi: #REVISI-{code} <catatan>",
            f"• Tolak: #TOLAK-{code} <alasan>",
        ]
    )


def _fields(text: str) -> list[tuple[str, str]] | None:
    """Isian "Label: isi" yang dipisah "|", atau None bila teksnya bukan bentuk itu."""
    if " | " not in text:
        return None
    parts = [p.strip() for p in text.split(" | ")]
    found = [FIELD.match(p) for p in parts]
    if sum(1 for m in found if m) < max(2, len(parts) // 2):
        return None
    fields: list[tuple[str, str]] = []
    for part, match in zip(parts, found, strict=True):
        if match:
            fields.append((match.group(1).strip(), match.group(2).strip()))
        elif fields:
            # Pemisah "|" di dalam isi: sambungkan ke isian sebelumnya
            label, value = fields[-1]
            fields[-1] = (label, f"{value} | {part}".strip(" |"))
    return fields


def _line(line: str) -> str | None:
    if TABLE_RULE.match(line):
        return None
    line = LINK.sub(r"\1 (\2)", line)
    line = re.sub(r"\*\*(.+?)\*\*", r"*\1*", line)
    line = re.sub(r"__(.+?)__", r"_\1_", line)
    if heading := HEADING.match(line):
        return f"*{heading.group(1).strip(' *')}*"
    if BULLET.match(line):
        return BULLET.sub("• ", line, count=1)
    if line.strip().startswith("|") and line.strip().endswith("|"):
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        return " · ".join(c for c in cells if c)
    return line.rstrip()


def tidy(text: str) -> str:
    """Teks hasil role menjadi pesan WhatsApp yang rapi."""
    text = CITATION.sub("", text or "").strip()
    fields = _fields(text)
    if fields is not None:
        blocks = [f"*{label}*\n{value}" for label, value in fields if value]
        text = "\n\n".join(blocks)
    lines = [line for raw in text.splitlines() if (line := _line(raw)) is not None]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _plain(line: str) -> str:
    line = LINK.sub(r"\1 (\2)", line)
    return re.sub(r"(\*\*|__)(.+?)\1", r"\2", line).strip()


def blocks(text: str) -> list[dict]:
    """
    Teks hasil role menjadi blok isi laporan (`letters.report`), agar keterampilan dokumen yang
    sudah ada yang membuat Word dan PDF-nya. Isinya tidak ditambah atau diubah, hanya disusun.
    """
    text = CITATION.sub("", text or "").strip()
    fields = _fields(text)
    if fields is not None:
        found: list[dict] = []
        for label, value in fields:
            if value:
                found += [{"type": "heading", "text": label}, {"type": "paragraph", "text": value}]
        return found
    found = []
    paragraph: list[str] = []

    def close_paragraph() -> None:
        if paragraph:
            found.append({"type": "paragraph", "text": " ".join(paragraph)})
            paragraph.clear()

    for raw in text.splitlines():
        line = raw.strip()
        if not line or TABLE_RULE.match(line):
            close_paragraph()
            continue
        heading = HEADING.match(line)
        bold_only = re.fullmatch(r"\*\*(.+?)\*\*:?", line)
        if heading or bold_only:
            close_paragraph()
            found.append({"type": "heading", "text": _plain((heading or bold_only).group(1))})
        elif BULLET.match(line):
            close_paragraph()
            item = _plain(BULLET.sub("", line, count=1))
            if found and found[-1]["type"] == "list":
                found[-1]["items"].append(item)
            else:
                found.append({"type": "list", "text": "", "items": [item]})
        elif line.startswith("|") and line.endswith("|"):
            close_paragraph()
            cells = [_plain(c) for c in line.strip("|").split("|")]
            if found and found[-1]["type"] == "table":
                found[-1]["rows"].append(cells)
            else:
                found.append({"type": "table", "rows": [cells]})
        else:
            paragraph.append(_plain(line))
    close_paragraph()
    return found
