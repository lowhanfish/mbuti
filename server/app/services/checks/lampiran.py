"""Pemeriksaan angka atas lampiran tugas, dijalankan bila `PRECHECK_NUMBERS` menyala."""

import asyncio
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import TaskAttachment
from app.services.checks.angka import check_pages, read_pdf_pages
from app.services.knowledge import storage

TITLE = (
    "Hasil pemeriksaan program (dihitung kode dari teks lampiran, bukan perkiraan; andalkan ini "
    "untuk angka, tanggal, dan nomor ganda; setiap temuan yang berasal dari sini wajib menyalin "
    "nominal, tanggal, dan nomor bukti persis seperti tertulis di sini)"
)


async def attachment_precheck(
    session: AsyncSession, organization_id: uuid.UUID, attachment_ids: list[uuid.UUID]
) -> str | None:
    if not attachment_ids:
        return None
    rows = await session.scalars(
        select(TaskAttachment).where(
            TaskAttachment.id.in_(attachment_ids),
            TaskAttachment.organization_id == organization_id,
            TaskAttachment.mime_type == "application/pdf",
        )
    )
    pages: list[str] = []
    for attachment in rows:
        data = await asyncio.to_thread(storage.path_of(attachment.storage_path).read_bytes)
        try:
            pages += await asyncio.to_thread(read_pdf_pages, data)
        except Exception:  # noqa: BLE001 - PDF rusak: lewati, model tetap membaca gambarnya
            continue
    return check_pages(pages)
