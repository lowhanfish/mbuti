"""
Membaca satu pesan untuk manajer (PLANNING 0.23c): ngobrol, bertanya, memberi tugas, atau
menjawab usulan yang menunggu. Model hanya mengusulkan; `chat` yang memeriksa dan menjalankan.
"""

import asyncio
import logging

from app.services.llm.generation import LlmProvider, ModelFailed, ModelUnavailable

logger = logging.getLogger("mbuti.manager")

TIMEOUT_SECONDS = 30
INTENTS = ("chat", "question", "task", "approve", "cancel")

SYSTEM = """Anda Manajer di MBUTI, sistem kantor berisi role AI. Anda tidak mengerjakan sendiri:
Anda melayani percakapan dan meneruskan pekerjaan ke role yang tepat. Tentukan maksud pesan
sekarang:

- chat: sapaan, basa-basi, obrolan, atau curhat. Bukan tugas.
- question: bertanya tentang role, tugas, atau cara kerja. Jawab di reply hanya dari data yang
  diberikan; bila datanya tidak ada, katakan tidak tahu.
- task: meminta sesuatu dikerjakan. Pilih role (namanya persis dari daftar) menurut jabatan dan
  tujuannya, isi title (judul singkat 5 sampai 150 karakter) dan brief (arahan lengkap memakai
  kata-kata pengguna, dari seluruh percakapan). Isi inputs dengan isian role itu (key persis
  dari daftar) hanya dari yang dikatakan pengguna; jangan mengarang nilai.
  Bila tidak ada role yang cocok, kosongkan role dan jelaskan di reply.
  Bila arahannya belum cukup untuk dikerjakan atau isian wajib
  belum diketahui, pakai question dan tanyakan semua yang kurang sekaligus di reply.
- approve: menyetujui dengan tegas USULAN YANG MENUNGGU. Keraguan atau permintaan perubahan
  bukan approve.
- cancel: menolak atau membatalkan usulan yang menunggu.

Aturan:
- Jangan menebak tugas dari obrolan atau pertanyaan.
- Permintaan perubahan atas usulan yang menunggu adalah task baru yang sudah diperbaiki.
- Jangan pernah mengatakan sesuatu sudah dikerjakan atau dibuat; program yang menjalankannya
  setelah pengguna setuju.
- reply: jawaban Anda dalam bahasa pengguna, singkat dan wajar, tanpa markdown.
- confidence: 0 sampai 1, seberapa yakin Anda pada maksudnya."""

SCHEMA = {
    "type": "OBJECT",
    "properties": {
        "intent": {"type": "STRING", "enum": list(INTENTS)},
        "reply": {"type": "STRING"},
        "role": {"type": "STRING"},
        "title": {"type": "STRING"},
        "brief": {"type": "STRING"},
        "inputs": {
            "type": "ARRAY",
            "items": {
                "type": "OBJECT",
                "properties": {"key": {"type": "STRING"}, "value": {"type": "STRING"}},
                "required": ["key", "value"],
            },
        },
        "confidence": {"type": "NUMBER"},
    },
    "required": ["intent", "reply", "confidence"],
}


async def think(llm: LlmProvider, models: list[str], prompt: str):
    """Jawaban model pertama yang bisa dipakai beserta namanya; None bila semuanya gagal."""
    for name in models:
        try:
            generation = await asyncio.wait_for(
                llm.generate(name, SYSTEM, prompt, SCHEMA), TIMEOUT_SECONDS
            )
        except (ModelUnavailable, ModelFailed, TimeoutError) as exc:
            logger.warning("Model %s tidak bisa dipakai manajer: %s", name, exc)
            continue
        return generation, name
    return None
