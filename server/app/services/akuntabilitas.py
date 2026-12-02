"""Catatan unduhan dan peringatan tanggung jawab."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.models import DownloadLog, ResponsibilityAck

# Naikkan bila teks berubah agar pemilik membaca ulang
RESPONSIBILITY_VERSION = 1


def responsibility_text(role_name: str) -> str:
    return (
        f"Anda penanggung jawab role {role_name}. Hasil kerja role ini menjadi tanggung "
        "jawab Anda: "
        "periksa isi dan risikonya sebelum menyetujui, karena risikonya ditanggung penanggung "
        "jawab role. "
        "Setiap persetujuan Anda, di aplikasi maupun lewat WhatsApp, dicatat beserta apa yang "
        "Anda lihat. "
        "Keamanan akun Anda, dan penyebaran data di luar sistem (misalnya berkas yang diunduh lalu "
        "dibagikan), juga menjadi tanggung jawab Anda sebagai pemegang akun. Setiap pengunduhan "
        "berkas dicatat."
    )


async def log_download(
    session: AsyncSession,
    member: CurrentMember,
    kind: str,
    object_id: object,
    file_name: str,
    task_id: uuid.UUID | None = None,
) -> None:
    session.add(
        DownloadLog(
            organization_id=member.organization_id,
            member_id=member.membership.id,
            member_name=member.user.full_name,
            kind=kind,
            object_id=str(object_id)[:60],
            file_name=file_name[:200],
            task_id=task_id,
        )
    )
    await session.commit()


async def acknowledged(session: AsyncSession, member: CurrentMember, agent_id: uuid.UUID) -> bool:
    return (
        await session.scalar(
            select(ResponsibilityAck.id).where(
                ResponsibilityAck.agent_id == agent_id,
                ResponsibilityAck.member_id == member.membership.id,
                ResponsibilityAck.text_version >= RESPONSIBILITY_VERSION,
            )
        )
        is not None
    )
