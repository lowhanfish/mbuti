"""
Memahami pesan bebas pemilik dengan model AI: minta lihat hasil, setuju, revisi, tolak, serahkan,
bertanya, meminta sesuatu yang baru (perintah), atau belum jelas, beserta pekerjaan yang
dimaksud. Tagar (#SETUJU-K014) tidak lewat sini; itu dibaca aturan pasti di `parse`.

Pengaman:
- Persetujuan dan delegasi hanya diterima bila model yakin (`MIN_CONFIDENCE`); bila tidak, pemilik
  ditanya. Revisi dan tolak tetap butuh catatan, lihat `masuk`.
- Kode pekerjaan hanya boleh salah satu yang sedang ditawarkan; kode karangan model dibuang.
- Bila model tidak bisa dipakai (kuota, galat, waktu habis), hasilnya None dan pemanggil memakai
  aturan lama. Hanya teks pesan, judul pekerjaan, dan pertanyaan sistem yang dikirim ke model;
  isi dokumen tidak.
"""

import asyncio
import logging
from dataclasses import dataclass, replace

from app.core.config import settings
from app.services.llm.generation import LlmProvider, ModelFailed, ModelUnavailable, get_llm_provider
from app.services.wa.parse import Intent

logger = logging.getLogger("mbuti.wa")

MIN_CONFIDENCE = 0.8
COMMANDS = ("task", "skill", "connect")
TIMEOUT_SECONDS = 20

SYSTEM = """Anda membaca pesan WhatsApp dari pengguna kepada MBUTI, sistem kantor AI. Pengguna
bisa sedang diminta menyetujui hasil kerja role AI, atau memberi permintaan baru. Tentukan maksud
pesannya:

- view: ingin melihat, membaca, atau dikirimi hasil/berkas/isinya dulu (mis. "coba lihat",
  "kirim dong captionnya", "mana hasilnya", "aku mau baca dulu").
- approve: menyetujui hasil dan boleh diteruskan (mis. "oke lanjut", "sudah bagus, teruskan").
- revise: meminta perbaikan; tulis apa yang harus diperbaiki di note, memakai kata-kata pemilik.
- reject: menolak atau menghentikan; tulis alasannya di note.
- delegate: menyerahkan semua langkah berikutnya tanpa ditanya lagi, dilihat di akhir.
- question: bertanya atau mengajak berdiskusi tentang pekerjaan atau hasilnya tanpa memutuskan
  (mis. "ini bisa dijadikan video?", "kenapa judulnya begitu?", "menurutmu lebih baik yang mana?").
- command: permintaan BARU yang bukan keputusan atas pekerjaan dalam daftar, ditujukan ke salah
  satu role di daftar role. action:
  - task: memberi tugas atau pekerjaan (mis. "Rani, buatkan caption acara besok").
  - skill: meminta role mempelajari atau menyusun cara kerja, SOP, atau langkah baru.
  - connect: meminta role disambungkan ke aplikasi atau layanan lain (mis. Google Drive).
  Isi role (hanya namanya, persis dari daftar role). Bila pengguna tidak menyebut nama atau
  berkata "yang cocok", "siapa saja", "terserah", PILIH SENDIRI role yang paling cocok dari
  jabatannya dan isi pesan serta percakapan sebelumnya (mis. pernah disarankan role tertentu);
  kosongkan hanya bila benar-benar tidak ada yang cocok. Judul dan arahan diambil dari seluruh
  percakapan, bukan hanya pesan terakhir,
  title (judul singkat 5 sampai 150 karakter), brief (arahan lengkap memakai kata-kata pengguna),
  app (nama aplikasi untuk connect).
- unclear: tidak jelas, basa-basi, atau mencampur maksud yang bertentangan.

Aturan:
- Persetujuan harus tegas. "setuju tapi ...", "oke nanti dulu", atau keraguan apa pun bukan approve.
- Bila pesan menyetujui sambil meminta perubahan, itu revise.
- code: kode pekerjaan yang dimaksud, hanya dari daftar. Kenali dari kode, judul, nama role,
  atau pertanyaannya (mis. "yang ke Wekowa"). Bila ada beberapa pekerjaan dan tidak bisa
  ditentukan, kosongkan.
- format: bentuk yang diminta untuk view. pdf, docx (Word), atau xlsx (Excel) bila pemilik meminta
  berkas itu (mis. "konversi ke pdf", "kirim versi word-nya", "minta excelnya"); text bila tidak.
- Kode C (mis. C001) adalah usulan cara kerja baru untuk role. "simpan", "oke simpan", "boleh
  disimpan" berarti approve untuk usulan itu; perbaikan langkahnya berarti revise.
- confidence: 0 sampai 1, seberapa yakin Anda pada maksud DAN kodenya.
- Pertanyaan tentang pekerjaan dalam daftar adalah question, bukan command.
- Jangan pernah menebak persetujuan atau perintah.
- command hanya bila pesan SEKARANG meminta sesuatu; sapaan atau basa-basi bukan command, walau
  di percakapan sebelumnya ada permintaan.
- utuh: tulis ulang pesan sekarang menjadi satu kalimat lengkap yang bisa dipahami tanpa
  percakapan ("yang itu" diisi dengan yang dimaksud), tanpa menambah maksud baru."""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "intent": {
            "type": "STRING",
            "enum": [
                "view",
                "approve",
                "revise",
                "reject",
                "delegate",
                "question",
                "command",
                "unclear",
            ],
        },
        "action": {"type": "STRING", "enum": ["task", "skill", "connect"]},
        "role": {"type": "STRING"},
        "title": {"type": "STRING"},
        "brief": {"type": "STRING"},
        "app": {"type": "STRING"},
        "code": {"type": "STRING"},
        "note": {"type": "STRING"},
        "utuh": {"type": "STRING"},
        "format": {"type": "STRING", "enum": ["text", "pdf", "docx", "xlsx"]},
        "confidence": {"type": "NUMBER"},
    },
    "required": ["intent", "code", "note", "confidence"],
}


@dataclass
class Job:
    code: str
    title: str
    agent: str
    question: str


def _prompt(
    text: str,
    jobs: list[Job],
    history: list[tuple[str, str]],
    replied: str | None,
    roles: list[str],
    titles: dict[str, str] | None = None,
) -> str:
    lines = ["Role yang bisa diberi permintaan: " + (", ".join(roles) or "(tidak ada)")]
    if titles:
        lines.append(
            "Jabatan tiap role: " + "; ".join(f"{n} = {t}" for n, t in titles.items() if t)
        )
    lines.append("Pekerjaan dan usulan yang menunggu keputusan pemilik:")
    lines += [f"- {j.code}: {j.title} | dari role {j.agent} | {j.question}" for j in jobs] or [
        "- (tidak ada)"
    ]
    if history:
        lines.append("\nPercakapan terakhir (lama ke baru):")
        lines += [f"{'MBUTI' if d == 'out' else 'Pemilik'}: {b[:300]}" for d, b in history]
    if replied:
        lines.append(f"\nPesan ini membalas (reply) pesan MBUTI berikut:\n{replied[:500]}")
    lines.append(f"\nPesan pemilik sekarang:\n{text[:1000]}")
    return "\n".join(lines)


def models() -> list[str]:
    """Urutan model untuk WhatsApp: yang cepat dulu, lalu cadangan bila penuh."""
    if settings.LLM_PROVIDER == "local":
        return [settings.LOCAL_LLM_MODEL]
    return list(dict.fromkeys([settings.LLM_MODEL_FAST, settings.LLM_MODEL_BALANCED]))


async def generate(llm: LlmProvider, system: str, prompt: str, schema: dict, timeout: float):
    """
    Satu jawaban model beserta nama modelnya. Bila satu model penuh, gagal, atau lambat, model
    berikutnya dicoba; galat terakhir diteruskan bila semuanya tidak bisa.
    """
    failure: Exception | None = None
    for name in models():
        try:
            return await asyncio.wait_for(llm.generate(name, system, prompt, schema), timeout), name
        except (ModelUnavailable, ModelFailed, TimeoutError) as exc:
            logger.warning("Model %s tidak bisa dipakai untuk WhatsApp: %s", name, exc)
            failure = exc
    raise failure


def to_intent(data: dict, jobs: list[Job]) -> Intent:
    meaning = " ".join(str(data.get("utuh") or "").split())[:1000]
    return replace(_intent(data, jobs), standalone=meaning)


def _intent(data: dict, jobs: list[Job]) -> Intent:
    codes = {j.code for j in jobs}
    code = str(data.get("code") or "").upper() or None
    if code not in codes:
        code = None
    kind = data.get("intent")
    note = str(data.get("note") or "").strip()[:1000]
    try:
        confidence = float(data.get("confidence") or 0)
    except (TypeError, ValueError):
        confidence = 0.0
    if kind == "view":
        wanted = data.get("format")
        return Intent(
            "view", code=code, wanted=wanted if wanted in ("pdf", "docx", "xlsx") else None
        )
    if kind in ("approve", "delegate", "command") and confidence < MIN_CONFIDENCE:
        return Intent("unknown", code=code, why="model belum yakin")
    if kind == "approve":
        return Intent("decision", "approved", code)
    if kind == "delegate":
        return Intent("delegate", code=code, note=note)
    if kind in ("revise", "reject"):
        return Intent("decision", "revise" if kind == "revise" else "rejected", code, note)
    if kind == "command":
        command = {
            "action": data.get("action") if data.get("action") in COMMANDS else "task",
            "role": str(data.get("role") or "").strip()[:80],
            "title": " ".join(str(data.get("title") or "").split())[:150],
            "brief": str(data.get("brief") or "").strip()[:4000],
            "app": " ".join(str(data.get("app") or "").split())[:80],
        }
        return Intent("command", command=command)
    if kind == "question":
        # Dijawab role sendiri (`diskusi`); tidak pernah dianggap keputusan
        return Intent("discuss", code=code)
    return Intent("unknown", code=code, why="belum jelas")


async def understand(
    text: str,
    jobs: list[Job],
    history: list[tuple[str, str]],
    replied: str | None,
    llm: LlmProvider | None = None,
    roles: list[str] | None = None,
    titles: dict[str, str] | None = None,
) -> Intent | None:
    """Maksud pesan menurut model, atau None bila model tidak bisa dipakai."""
    llm = llm or get_llm_provider()
    try:
        generation, _ = await generate(
            llm,
            SYSTEM,
            _prompt(text, jobs, history, replied, roles or [], titles),
            SCHEMA,
            TIMEOUT_SECONDS,
        )
    except (ModelUnavailable, ModelFailed, TimeoutError) as exc:
        logger.warning("Model tidak bisa membaca pesan WhatsApp, memakai aturan: %s", exc)
        return None
    if "intent" not in generation.data:
        return None
    return to_intent(generation.data, jobs)
