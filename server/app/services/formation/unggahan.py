"""
Skill unggahan (PLANNING 0.19): satu berkas `.md` seperti `SKILL.md`. Isinya hanya dibaca, tidak
dijalankan. Berkas yang memuat rahasia ditolak: akun dan OTP tempatnya di brankas.
"""

import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import UnprocessableEntityException as Refused
from app.models import UploadedSkill

MAX_BODY = 20_000
# Semua skill aktif satu role dibaca utuh, jadi jumlahnya dibatasi
MAX_TOTAL = 40_000
SECRETS = (
    (
        re.compile(
            r"(?i)\b(password|passwd|kata[ _-]?sandi|sandi|pin|otp|totp|secret|token|api[ _-]?key)"
            r"\b[*`\s]*[:=]\s*[`\"']?(?![<\[{(])\S{4,}"
        ),
        "password, OTP, atau kunci",
    ),
    (re.compile(r"\b(?=[A-Z2-7]*[2-7])[A-Z2-7]{26,}\b"), "kunci authenticator"),
    (re.compile(r"\b(19|20)\d{16}\b"), "NIP"),
)


def parse(filename: str, content: str) -> dict:
    """Nama, uraian, dan petunjuk dari berkas; kepala `---` dipakai bila ada."""
    if not filename.lower().endswith(".md"):
        raise Refused("Berkas skill harus berakhiran .md.")
    text = content.replace("\r\n", "\n").lstrip("\ufeff").strip()
    meta: dict[str, str] = {}
    if match := re.match(r"---\n(.*?)\n---\n?", text, re.S):
        for line in match.group(1).splitlines():
            key, separator, value = line.partition(":")
            if separator and key == key.strip():
                meta[key.lower()] = value.strip().strip("\"'")
        text = text[match.end() :].strip()
    if not text:
        raise Refused("Berkas skill tidak berisi petunjuk.")
    if len(text) > MAX_BODY:
        raise Refused(f"Berkas terlalu panjang; paling banyak {MAX_BODY} huruf.")
    for number, line in enumerate(content.splitlines(), 1):
        for pattern, what in SECRETS:
            if pattern.search(line):
                raise Refused(
                    f"Baris {number} tampak memuat {what}. Hapus dulu; simpan akun di brankas."
                )
    heading = re.search(r"^#+\s+(.+)$", text, re.M)
    paragraph = next(
        (p for p in text.split("\n\n") if p.strip() and not p.lstrip().startswith(("#", "```"))), ""
    )
    stem = filename.rsplit("/", 1)[-1][:-3]
    return {
        "name": (meta.get("name") or (heading.group(1) if heading else stem)).strip()[:120],
        "description": " ".join((meta.get("description") or paragraph).split())[:600],
        "body": text,
        "version": meta.get("version", "")[:40],
        "license": meta.get("license", "")[:120],
    }


async def active(session: AsyncSession, agent_id: uuid.UUID) -> list[tuple[str, str]]:
    """(nama, petunjuk) skill aktif sebuah role, urut waktu unggah."""
    rows = await session.execute(
        select(UploadedSkill.name, UploadedSkill.body)
        .where(UploadedSkill.agent_id == agent_id, UploadedSkill.status == "active")
        .order_by(UploadedSkill.created_at)
    )
    return [(name, body) for name, body in rows]


def as_text(skills: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"## {name}\n{body}" for name, body in skills)
