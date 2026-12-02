"""Antrean pesan keluar: dicatat di database lebih dulu, dikirim lewat kanal oleh worker."""

import logging
import uuid

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import WaMessage
from app.services.wa.channel import Channel, ChannelError, get_channel

logger = logging.getLogger("mbuti.wa")
MAX_ATTEMPTS = 3


def queue(
    session: AsyncSession,
    organization_id: uuid.UUID | None,
    phone: str,
    body: str,
    *,
    request_id: uuid.UUID | None = None,
    reply_to_ref: str | None = None,
) -> WaMessage:
    """Mencatat pesan keluar. Pemanggil yang menyimpan transaksinya; pengiriman menyusul."""
    message = WaMessage(
        organization_id=organization_id,
        direction="out",
        phone=phone,
        body=body,
        channel=settings.WA_CHANNEL,
        status="queued",
        request_id=request_id,
        reply_to_ref=reply_to_ref,
    )
    if settings.WA_CHANNEL == "mock":
        # Kanal tiruan tidak mengirim ke mana-mana: langsung dianggap terkirim, tanpa worker
        message.status = "sent"
        message.provider_ref = f"mock-{uuid.uuid4().hex[:16]}"
    else:
        # Setelah transaksi tersimpan, worker diminta mengirim (bila Redis mati, penyapu menyusul)
        session.info["wa_flush"] = True
    session.add(message)
    return message


async def deliver_queued(
    sessions: async_sessionmaker[AsyncSession], channel: Channel | None = None, limit: int = 50
) -> int:
    """Kirim pesan yang antre. Mengembalikan jumlah yang terkirim."""
    channel = channel or get_channel()
    sent = 0
    async with sessions() as session:
        rows = list(
            await session.scalars(
                select(WaMessage)
                .where(WaMessage.direction == "out", WaMessage.status == "queued")
                .order_by(WaMessage.created_at)
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )
        for message in rows:
            message.attempts += 1
            try:
                message.provider_ref = await channel.send(message.phone, message.body)
                message.status = "sent"
                sent += 1
            except ChannelError as exc:
                logger.warning("Pesan WhatsApp gagal dikirim (%s): %s", message.id, exc)
                if message.attempts >= MAX_ATTEMPTS:
                    message.status = "failed"
        await session.commit()
    return sent


@event.listens_for(Session, "after_commit")
def _after_commit(session: Session) -> None:
    if session.info.pop("wa_flush", False):
        trigger_delivery()


def trigger_delivery() -> None:
    """Minta worker mengirim sekarang. Gagal tidak berbahaya: penyapu berkala yang menyusul."""
    if settings.WA_CHANNEL == "mock":
        return
    try:
        from app.workers.wa import send_queued

        send_queued.apply_async(queue="default")
    except Exception:  # noqa: BLE001 - Redis mati tidak boleh menggagalkan transaksi
        logger.warning("Worker WhatsApp tidak bisa diminta; menunggu penyapu berkala.")
