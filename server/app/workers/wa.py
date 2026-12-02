"""Pekerjaan WhatsApp: mengirim pesan antre dan mengingatkan pemilik (jarang)."""

import asyncio

from sqlalchemy.ext.asyncio import async_sessionmaker
from sqlalchemy.pool import NullPool

from app.db.engine import build_async_engine
from app.workers.celery_app import celery_app


def _run(job):
    async def run():
        engine = build_async_engine(poolclass=NullPool)
        try:
            return await job(async_sessionmaker(bind=engine, expire_on_commit=False))
        finally:
            await engine.dispose()

    return asyncio.run(run())


@celery_app.task(name="app.workers.wa.send_queued")
def send_queued() -> int:
    from app.services.wa.outbox import deliver_queued  # noqa: PLC0415

    return _run(deliver_queued)


@celery_app.task(name="app.workers.wa.remind")
def remind() -> int:
    from app.services.wa.pengingat import remind_open  # noqa: PLC0415

    return _run(remind_open)
