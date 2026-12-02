"""Berkas yang diterima dari aplikasi (kontrak 22.7)."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.endpoints.admin.kerja_aplikasi.schema import AppFileItem
from app.models import AppFile


async def file_items(session: AsyncSession, *filters) -> list[AppFileItem]:
    found = await session.scalars(
        select(AppFile).where(*filters).order_by(AppFile.created_at, AppFile.id)
    )
    return [
        AppFileItem(
            id=str(item.id),
            name=item.name,
            mime_type=item.mime_type,
            size_bytes=item.size_bytes,
            source=item.source,
            check=item.check_status,
            check_detail=item.check_detail,
            url=f"/api/v1/admin/kerja-aplikasi/{item.run_id}/berkas/{item.id}",
        )
        for item in found
    ]
