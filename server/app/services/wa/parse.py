"""
Membaca maksud pesan pemilik: setuju, revisi, tolak, atau serahkan semuanya. Aturan utamanya:
yang tidak jelas TIDAK PERNAH dianggap setuju. Bila ada isyarat yang bertentangan, pertanyaan,
atau syarat ("tapi", "kecuali"), hasilnya `unknown` dan pemilik ditanya ulang.
"""

import re
from dataclasses import dataclass

TAG = re.compile(r"#\s*(setuju|revisi|tolak|serahkan)\b\s*[-_:]?\s*(k\d{3,})?", re.IGNORECASE)
CODE = re.compile(r"\b(k\d{3,})\b", re.IGNORECASE)
TAG_DECISION = {
    "setuju": "approved",
    "revisi": "revise",
    "tolak": "rejected",
    "serahkan": "delegate",
}

DELEGATE = (
    "kerjakan semua",
    "kerjakan semuanya",
    "lihat di akhir",
    "lihat hasilnya di akhir",
    "lihat hasil di akhir",
    "lihat nanti di akhir",
    "lanjutkan semuanya",
    "teruskan semuanya",
    "serahkan semuanya",
)
REJECT_PHRASES = (
    "tidak setuju",
    "belum setuju",
    "tidak boleh",
    "tidak usah dilanjut",
    "jangan dilanjut",
    "jangan lanjut",
    "tidak jadi",
)
REJECT_WORDS = {"tolak", "ditolak", "batal", "batalkan", "jangan"}
REVISE_WORDS = {
    "revisi",
    "perbaiki",
    "diperbaiki",
    "perbaikan",
    "ubah",
    "diubah",
    "ganti",
    "diganti",
    "koreksi",
    "salah",
    "kurang",
    "tambahkan",
    "tambah",
    "sesuaikan",
}
APPROVE_WORDS = {
    "setuju",
    "disetujui",
    "oke",
    "ok",
    "okay",
    "lanjut",
    "lanjutkan",
    "acc",
    "approve",
    "boleh",
    "siap",
    "silakan",
    "silahkan",
}
APPROVE_PHRASES = ("sudah benar", "sudah sesuai", "sudah bagus")
CONDITIONAL = {
    "tapi",
    "tetapi",
    "namun",
    "kecuali",
    "asal",
    "asalkan",
    "cuma",
    "hanya",
    "belum",
    "nanti",
}
QUESTION = {"apakah", "bagaimana", "kenapa", "mengapa", "kapan", "siapa", "mana", "berapa"}


@dataclass
class Intent:
    # decision, delegate, atau unknown
    kind: str
    decision: str | None = None
    code: str | None = None
    # Catatan untuk revisi atau alasan untuk tolak
    note: str = ""
    why: str = ""


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def read(text: str) -> Intent:
    codes = {c.upper() for c in CODE.findall(text)}
    code = next(iter(codes)) if len(codes) == 1 else None
    if len(codes) > 1:
        return Intent("unknown", why="beberapa kode disebut")

    tags = TAG.findall(text)
    if tags:
        kinds = {TAG_DECISION[verb.lower()] for verb, _ in tags}
        tag_codes = {c.upper() for _, c in tags if c}
        if len(kinds) > 1 or len(tag_codes) > 1 or (tag_codes and code and tag_codes != {code}):
            return Intent("unknown", why="tagar bertentangan")
        kind = kinds.pop()
        note = TAG.sub(" ", text, count=1)
        note = re.sub(r"\s+", " ", CODE.sub("", note)).strip(" ,.:-")
        return Intent(
            "delegate" if kind == "delegate" else "decision",
            None if kind == "delegate" else kind,
            (tag_codes and next(iter(tag_codes))) or code,
            note,
        )

    cleaned = re.sub(r"\s+", " ", CODE.sub("", text)).strip()
    lower = cleaned.lower()
    words = set(_tokens(lower))
    if "?" in text or words & QUESTION:
        return Intent("unknown", code=code, why="pertanyaan")
    if words & CONDITIONAL:
        return Intent("unknown", code=code, why="bersyarat")

    delegate = any(p in lower for p in DELEGATE)
    reject = any(p in lower for p in REJECT_PHRASES) or bool(words & REJECT_WORDS)
    revise = bool(words & REVISE_WORDS)
    # "tidak setuju" memuat "setuju", jadi frasa penolakan dibuang sebelum membaca persetujuan
    stripped = lower
    for phrase in REJECT_PHRASES:
        stripped = stripped.replace(phrase, " ")
    approve = bool(set(_tokens(stripped)) & APPROVE_WORDS) or any(
        p in stripped for p in APPROVE_PHRASES
    )

    if delegate and not (reject or revise):
        return Intent("delegate", code=code, note=cleaned)
    positives = [
        name
        for name, hit in (("approved", approve), ("revise", revise), ("rejected", reject))
        if hit
    ]
    if len(positives) != 1 or delegate:
        return Intent(
            "unknown",
            code=code,
            why="maksud tidak jelas" if not positives else "isyarat bertentangan",
        )
    return Intent("decision", positives[0], code, cleaned if positives[0] != "approved" else "")
