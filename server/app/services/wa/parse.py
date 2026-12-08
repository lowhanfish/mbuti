"""
Membaca maksud pesan pemilik: setuju, revisi, tolak, atau serahkan semuanya. Aturan utamanya:
yang tidak jelas TIDAK PERNAH dianggap setuju. Bila ada isyarat yang bertentangan, pertanyaan,
atau syarat ("tapi", "kecuali"), hasilnya `unknown` dan pemilik ditanya ulang.
"""

import re
from dataclasses import dataclass

# K001: persetujuan pekerjaan; C001: usulan cara kerja baru (PLANNING 0.17)
TAG = re.compile(
    r"#\s*(setuju|revisi|tolak|serahkan|lihat)\b\s*[-_:]?\s*([kc]\d{3,})?", re.IGNORECASE
)
CODE = re.compile(r"\b([kc]\d{3,})\b", re.IGNORECASE)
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
    # decision, delegate, view, discuss dan command (hanya dari model), atau unknown
    kind: str
    decision: str | None = None
    code: str | None = None
    # Catatan untuk revisi atau alasan untuk tolak
    note: str = ""
    why: str = ""
    # Untuk lihat: bentuk berkas yang diminta (pdf, docx, xlsx); None berarti teks
    wanted: str | None = None
    # Untuk command (hanya dari model): {"action", "role", "title", "brief", "app"}
    command: dict | None = None
    # Pesan yang ditulis ulang utuh oleh model (untuk obrolan dan pencarian dokumen)
    standalone: str = ""


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


GREETINGS = {
    "halo",
    "hallo",
    "hello",
    "hai",
    "hay",
    "hi",
    "hy",
    "hei",
    "hey",
    "pagi",
    "siang",
    "sore",
    "malam",
    "selamat",
    "assalamualaikum",
    "permisi",
}
GREETING_FILLER = {"pak", "bu", "kak", "mas", "mbak", "bro", "apa", "kabar", "ya"}


def is_greeting(text: str) -> bool:
    """Sapaan saja ("hy kiken"), boleh dengan satu nama. Tidak pernah dibaca sebagai pekerjaan."""
    words = _tokens(text)
    if not words or len(words) > 5 or words[0] not in GREETINGS:
        return False
    return sum(w not in GREETINGS | GREETING_FILLER for w in words) <= 1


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


# Label pilihan yang ikut tersalin dari pesan MBUTI ("• Tolak: #TOLAK-K003 ...")
CHOICE_LABEL = re.compile(r"^\W*(?:setuju|revisi|tolak)\s*:\s*", re.IGNORECASE)


def read(text: str) -> Intent:
    codes = {c.upper() for c in CODE.findall(text)}
    tags = TAG.findall(text)
    if tags:
        kinds = {TAG_DECISION[verb.lower()] for verb, _ in tags}
        tag_codes = {c.upper() for _, c in tags if c}
        if len(kinds) > 1 or len(tag_codes) > 1:
            return Intent("unknown", why="tagar bertentangan")
        if tag_codes:
            # Kode di tagar yang menentukan; kode lain di catatan hanya bagian dari alasannya
            # ("#TOLAK-K003 karena kita sudah memiliki K004")
            code = next(iter(tag_codes))
        elif len(codes) > 1:
            return Intent("unknown", why="beberapa kode disebut")
        else:
            code = next(iter(codes), None)
        kind = kinds.pop()
        if kind in ("approved", "delegate") and codes - {code}:
            # Persetujuan tidak pernah ditebak: "#SETUJU K003 K004" ditanyakan
            return Intent("unknown", why="beberapa kode disebut")
        if kind == "view":
            return Intent("view", code=code, wanted=wanted_format(text))
        note = CHOICE_LABEL.sub("", TAG.sub(" ", text, count=1).strip())
        if not tag_codes and code:
            note = re.sub(rf"\b{code}\b", "", note, flags=re.IGNORECASE)
        note = re.sub(r"\s+", " ", note).strip(" ,.:-")
        return Intent(
            "delegate" if kind == "delegate" else "decision",
            None if kind == "delegate" else kind,
            code,
            note,
        )

    code = next(iter(codes)) if len(codes) == 1 else None
    if len(codes) > 1:
        return Intent("unknown", why="beberapa kode disebut")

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
