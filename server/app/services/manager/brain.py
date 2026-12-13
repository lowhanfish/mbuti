"""
Membaca satu pesan untuk manajer (PLANNING 0.23c): ngobrol, bertanya, memberi tugas, atau
menjawab usulan yang menunggu. Model hanya mengusulkan; `chat` yang memeriksa dan menjalankan.
"""

import asyncio
import logging

from app.services.llm.generation import LlmProvider, ModelFailed, ModelUnavailable

logger = logging.getLogger("mbuti.manager")

TIMEOUT_SECONDS = 30
INTENTS = ("chat", "question", "task", "skill", "approve", "cancel")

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
- skill: meminta role mempelajari atau menyusun cara kerja atau SOP baru. Isi role (namanya persis
  dari daftar) dan brief (cara kerja apa yang diminta).
- approve: menyetujui dengan tegas USULAN YANG MENUNGGU. Keraguan atau permintaan perubahan
  bukan approve.
- cancel: menolak atau membatalkan usulan yang menunggu.

Alur beberapa langkah (tetap intent task):
- Bila ALUR TERSIMPAN cocok dengan jenis pekerjaannya, isi flow dengan namanya persis.
- Bila tidak ada role yang cocok, atau hasilnya perlu diperiksa atau disetujui sebelum dipakai
  (mis. surat dinas), dan tidak ada alur tersimpan yang cocok, isi plan dan kosongkan role:
  name (jenis pekerjaan, mis. Surat undangan), description, steps berurutan {role, action work
  atau review}, final_approval (true bila pengguna perlu menyetujui hasil akhir), dan new_roles
  untuk role yang belum ada {name: nama panggilan orang Indonesia yang belum dipakai, title:
  jabatan, goal, instructions: cara kerja singkat dan jelas}.
- Pakai role yang sudah ada bila cocok, dan role baru sesedikit mungkin. Pemeriksa harus role
  lain dari pembuatnya. Satu role hanya satu langkah. Persetujuan manusia bukan role.
- Arahan yang cukup untuk hasil pertama tidak perlu ditanyakan sampai rinci; bagian yang belum
  diketahui akan ditulis sebagai isian kosong.

Aturan:
- Jangan menebak tugas dari obrolan atau pertanyaan.
- Menyambungkan role ke aplikasi atau layanan lain belum tersedia: katakan begitu (intent chat).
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
        "flow": {"type": "STRING"},
        "plan": {
            "type": "OBJECT",
            "properties": {
                "name": {"type": "STRING"},
                "description": {"type": "STRING"},
                "final_approval": {"type": "BOOLEAN"},
                "new_roles": {
                    "type": "ARRAY",
                    "items": {
                        "type": "OBJECT",
                        "properties": {
                            "name": {"type": "STRING"},
                            "title": {"type": "STRING"},
                            "goal": {"type": "STRING"},
                            "instructions": {"type": "STRING"},
                        },
                        "required": ["name", "title", "goal", "instructions"],
                    },
                },
                "steps": {
                    "type": "ARRAY",
                    "items": {
                        "type": "OBJECT",
                        "properties": {
                            "role": {"type": "STRING"},
                            "action": {"type": "STRING", "enum": ["work", "review"]},
                        },
                        "required": ["role", "action"],
                    },
                },
            },
            "required": ["name", "steps", "final_approval"],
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
