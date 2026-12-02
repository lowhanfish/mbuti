"""Pengingat ke pemilik: jarang dan tidak berulang-ulang (bawaan sekali, setelah 24 jam)."""

import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.models import Task, WaNumber, WaRequest
from app.models.base import utcnow
from app.services.wa import outbox


async def remind_open(sessions: async_sessionmaker[AsyncSession]) -> int:
    limit = utcnow() - datetime.timedelta(hours=settings.WA_REMIND_AFTER_HOURS)
    count = 0
    async with sessions() as session:
        rows = list(
            await session.scalars(
                select(WaRequest)
                .where(
                    WaRequest.status == "open",
                    WaRequest.reminders < settings.WA_MAX_REMINDERS,
                    WaRequest.created_at < limit,
                )
                .limit(100)
            )
        )
        for request in rows:
            number = await session.get(WaNumber, request.number_id) if request.number_id else None
            task = await session.get(Task, request.task_id)
            if number is None or number.status != "verified" or task is None:
                continue
            outbox.queue(
                session,
                request.organization_id,
                number.phone,
                f'[MBUTI] Pengingat: {request.code} "{task.title[:60]}" (versi {request.version}) '
                f"masih menunggu keputusan Anda. Balas dengan #SETUJU-{request.code}, "
                f"#REVISI-{request.code} <catatan>, atau #TOLAK-{request.code} <alasan>.",
            )
            request.reminders += 1
            request.reminded_at = utcnow()
            count += 1
        await session.commit()
    if count:
        outbox.trigger_delivery()
    return count
