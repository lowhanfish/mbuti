"""
Membaca maksud pesan pemilik: setuju, revisi, tolak, atau serahkan semuanya. Aturan utamanya:
yang tidak jelas TIDAK PERNAH dianggap setuju. Bila ada isyarat yang bertentangan, pertanyaan,
atau syarat ("tapi", "kecuali"), hasilnya `unknown` dan pemilik ditanya ulang.
"""

import re
from dataclasses import dataclass

TAG = re.compile(r"#\s*(setuju|revisi|tolak|serahkan|lihat)\b\s*[-_:]?\s*(k\d{3,})?", re.IGNORECASE)
CODE = re.compile(r"\b(k\d{3,})\b", re.IGNORECASE)
TAG_DECISION = {
    "setuju": "approved",
    "revisi": "revise",
    "tolak": "rejected",
    "serahkan": "delegate",
    "lihat": "view",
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
# Meminta hasilnya dikirim lewat WhatsApp untuk dibaca dulu; tidak pernah berarti setuju
VIEW_PHRASES = (
    "kirim hasil",
    "kirimkan hasil",
    "kirim dulu hasil",
    "kirimkan dulu hasil",
    "kirim berkas",
    "kirimkan berkas",
    "kirim file",
    "kirimkan file",
    "kirim dokumen",
    "kirimkan dokumen",
    "minta hasil",
    "lihat hasil",
    "lihat hasilnya",
    "lihat dulu hasil",
    "tampilkan hasil",
    "mau lihat",
    "ingin lihat",
    "mau melihat",
    "ingin melihat",
)
# Isyarat keputusan yang membuat permintaan lihat menjadi bertentangan
VIEW_CONFLICT = {"setuju", "disetujui", "acc", "approve", "lanjut", "lanjutkan"}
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
    # decision, delegate, view, discuss (hanya dari model), atau unknown
    kind: str
    decision: str | None = None
    code: str | None = None
    # Catatan untuk revisi atau alasan untuk tolak
    note: str = ""
    why: str = ""
    # Untuk lihat: bentuk berkas yang diminta (pdf, docx, xlsx); None berarti teks
    wanted: str | None = None


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


# Kata yang menyebut bentuk berkas: "konversi ke pdf", "kirim versi word", "excel-nya"
FORMAT_WORDS = (
    ("pdf", {"pdf"}),
    ("docx", {"word", "docx", "doc"}),
    ("xlsx", {"excel", "xlsx", "spreadsheet"}),
)


def wanted_format(text: str) -> str | None:
    # "pdfnya", "excelnya": akhiran -nya ditanggalkan
    words = {w[:-3] if w.endswith("nya") and len(w) > 5 else w for w in _tokens(text)}
    return next((kind for kind, names in FORMAT_WORDS if words & names), None)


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
        if kind == "view":
            return Intent(
                "view",
                code=(tag_codes and next(iter(tag_codes))) or code,
                wanted=wanted_format(text),
            )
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
    delegate = any(p in lower for p in DELEGATE)
    # "coba lihat K004": kata lihat bersama kode pekerjaan juga permintaan lihat, kecuali
    # ditunda ("nanti saya lihat dulu K004")
    wanted = wanted_format(lower)
    view = (
        any(p in lower for p in VIEW_PHRASES)
        or bool(
            code and words & {"lihat", "melihat", "kirim", "kirimkan"} and not words & CONDITIONAL
        )
        or bool(wanted and not words & CONDITIONAL)
    )
    if view and not delegate:
        # Diperiksa sebelum tanda tanya: "bisa kirim hasilnya?" tetap permintaan lihat
        conflict = words & (VIEW_CONFLICT | REJECT_WORDS | REVISE_WORDS) or any(
            p in lower for p in REJECT_PHRASES
        )
        if conflict:
            return Intent("unknown", code=code, why="isyarat bertentangan")
        return Intent("view", code=code, wanted=wanted)
    if "?" in text or words & QUESTION:
        return Intent("unknown", code=code, why="pertanyaan")
    if words & CONDITIONAL:
        return Intent("unknown", code=code, why="bersyarat")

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
