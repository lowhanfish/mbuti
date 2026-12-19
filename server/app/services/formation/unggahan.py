"""
Skill unggahan (PLANNING 0.19): satu berkas `.md` seperti `SKILL.md`. Isinya hanya dibaca, tidak
dijalankan. Berkas yang memuat rahasia ditolak: akun dan OTP tempatnya di brankas.

Cakupannya satu role, atau satu aplikasi untuk seluruh organisasi.
"""

import re
import uuid

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, NotFoundException
from app.core.exceptions import UnprocessableEntityException as Refused
from app.models import UploadedSkill
from app.models.base import utcnow
from app.services.formation import usulan

NOT_FOUND = "Skill tidak ditemukan."
MAX_BODY = 20_000
# Semua skill aktif satu cakupan dibaca utuh, jadi jumlahnya dibatasi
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


def _scope(organization_id: uuid.UUID, agent_id: uuid.UUID | None, app_origin: str | None) -> tuple:
    return (
        UploadedSkill.organization_id == organization_id,
        UploadedSkill.agent_id == agent_id,
        UploadedSkill.app_origin == app_origin,
    )


async def listed(
    session: AsyncSession, organization_id: uuid.UUID, agent_id: uuid.UUID | None
) -> list[UploadedSkill]:
    """Skill satu role, atau (tanpa `agent_id`) semua skill organisasi."""
    return list(
        await session.scalars(
            select(UploadedSkill)
            .where(
                UploadedSkill.organization_id == organization_id,
                UploadedSkill.agent_id == agent_id,
            )
            .order_by(UploadedSkill.created_at.desc())
        )
    )


async def find(
    session: AsyncSession,
    organization_id: uuid.UUID,
    agent_id: uuid.UUID | None,
    skill_id: uuid.UUID,
) -> UploadedSkill:
    skill = await session.scalar(
        select(UploadedSkill).where(
            UploadedSkill.id == skill_id,
            UploadedSkill.organization_id == organization_id,
            UploadedSkill.agent_id == agent_id,
        )
    )
    if skill is None:
        raise NotFoundException(NOT_FOUND)
    return skill


async def store(
    session: AsyncSession,
    organization_id: uuid.UUID,
    member_id: uuid.UUID,
    filename: str,
    content: str,
    *,
    agent_id: uuid.UUID | None = None,
    app_origin: str | None = None,
) -> UploadedSkill:
    """Simpan sebagai draf. Unggahan ulang sebelum disetujui menggantikan drafnya."""
    data = parse(filename, content)
    await session.execute(
        delete(UploadedSkill).where(
            *_scope(organization_id, agent_id, app_origin),
            UploadedSkill.name == data["name"],
            UploadedSkill.status == "draft",
        )
    )
    skill = UploadedSkill(
        organization_id=organization_id,
        agent_id=agent_id,
        app_origin=app_origin,
        filename=filename,
        flags=usulan.flags_in([], *data["body"].splitlines()),
        uploaded_by_member_id=member_id,
        **data,
    )
    session.add(skill)
    await session.flush()
    await session.refresh(skill)
    return skill


async def approve(session: AsyncSession, skill: UploadedSkill, member_id: uuid.UUID) -> None:
    if skill.status != "draft":
        raise ConflictException("Skill ini sudah aktif.")
    scope = _scope(skill.organization_id, skill.agent_id, skill.app_origin)
    # Versi lama bernama sama dihapus, bukan ditumpuk
    await session.execute(
        delete(UploadedSkill).where(
            *scope, UploadedSkill.name == skill.name, UploadedSkill.id != skill.id
        )
    )
    bodies = await session.scalars(
        select(UploadedSkill.body).where(*scope, UploadedSkill.status == "active")
    )
    if sum(len(body) for body in bodies) + len(skill.body) > MAX_TOTAL:
        raise ConflictException("Skill aktif sudah terlalu panjang; hapus salah satu dulu.")
    skill.status = "active"
    skill.approved_by_member_id = member_id
    skill.approved_at = utcnow()


async def active(session: AsyncSession, agent_id: uuid.UUID) -> list[tuple[str, str]]:
    """(nama, petunjuk) skill aktif sebuah role, urut waktu unggah."""
    return await _bodies(session, UploadedSkill.agent_id == agent_id)


async def for_apps(
    session: AsyncSession, organization_id: uuid.UUID, origins: frozenset[str]
) -> list[tuple[str, str]]:
    """Skill organisasi untuk aplikasi beralamat salah satu `origins`."""
    return await _bodies(
        session,
        UploadedSkill.organization_id == organization_id,
        UploadedSkill.app_origin.in_(origins),
    )


async def _bodies(session: AsyncSession, *where) -> list[tuple[str, str]]:
    rows = await session.execute(
        select(UploadedSkill.name, UploadedSkill.body)
        .where(*where, UploadedSkill.status == "active")
        .order_by(UploadedSkill.created_at)
    )
    return [(name, body) for name, body in rows]


def as_text(skills: list[tuple[str, str]]) -> str:
    return "\n\n".join(f"## {name}\n{body}" for name, body in skills)


def for_work(organization: list[tuple[str, str]], role: list[tuple[str, str]]) -> str:
    """Skill organisasi lalu skill role; bila bertentangan, skill role menang."""
    parts = []
    if organization:
        parts.append(f"Berlaku untuk seluruh organisasi:\n{as_text(organization)}")
    if role:
        rule = " (bila bertentangan dengan yang di atas, ikuti yang ini)" if organization else ""
        parts.append(f"Khusus role ini{rule}:\n{as_text(role)}")
    return "\n\n".join(parts)
