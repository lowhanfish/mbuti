"""Antrean pesan keluar: dicatat di database lebih dulu, dikirim lewat kanal oleh worker."""

import asyncio
import logging
import uuid

from sqlalchemy import event, select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import ResultDocument, WaMessage
from app.models.base import utcnow
from app.services.knowledge import storage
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
    attachment: dict | None = None,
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
        attachment=attachment,
        # Waktu antre, bukan waktu simpan: urutan kirim mengikuti urutan pesan diantrekan
        created_at=utcnow(),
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


def later(session: AsyncSession, **message) -> None:
    """Pesan (biasanya berkas) yang diantrekan sesudah balasan teks transaksi ini.

    Lihat `flush_later`."""
    session.info.setdefault("wa_later", []).append(message)


def flush_later(session: AsyncSession) -> None:
    for message in session.info.pop("wa_later", []):
        queue(session, **message)


async def deliver_queued(
    sessions: async_sessionmaker[AsyncSession], channel: Channel | None = None, limit: int = 50
) -> int:
    """Kirim pesan yang antre. Mengembalikan jumlah yang terkirim."""
    channel = channel or get_channel()
    sent = 0
    await _render_documents(sessions)
    async with sessions() as session:
        rows = list(
            await session.scalars(
                select(WaMessage)
                .where(WaMessage.direction == "out", WaMessage.status == "queued")
                # Dalam satu transaksi waktunya sama; teks dikirim sebelum berkasnya
                .order_by(WaMessage.created_at, WaMessage.attachment.is_not(None))
                .limit(limit)
                .with_for_update(skip_locked=True)
            )
        )
        for message in rows:
            message.attempts += 1
            try:
                if message.attachment:
                    message.provider_ref = await _send_file(session, channel, message)
                else:
                    message.provider_ref = await channel.send(message.phone, message.body)
                message.status = "sent"
                sent += 1
            except ChannelError as exc:
                logger.warning("Pesan WhatsApp gagal dikirim (%s): %s", message.id, exc)
                if message.attempts >= MAX_ATTEMPTS:
                    message.status = "failed"
        await session.commit()
    return sent


async def _render_documents(sessions: async_sessionmaker[AsyncSession]) -> None:
    """Berkas yang diminta lewat WhatsApp tetapi belum dibuat: dibuat dulu oleh keterampilan
    dokumen yang sama dengan di aplikasi, masing-masing di transaksinya sendiri."""
    from app.services.letters import documents  # noqa: PLC0415 - menghindari impor melingkar

    async with sessions() as session:
        ids = set(
            await session.scalars(
                select(WaMessage.attachment["document_id"].astext).where(
                    WaMessage.direction == "out",
                    WaMessage.status == "queued",
                    WaMessage.attachment["document_id"].astext.is_not(None),
                )
            )
        )
    for document_id in ids:
        try:
            async with sessions() as session:
                document = await session.get(ResultDocument, uuid.UUID(document_id))
                if document is not None and document.needs_render:
                    await documents.render_report(session, document)
        except Exception:
            logger.exception("Berkas %s untuk WhatsApp gagal dibuat", document_id)


async def _path(session: AsyncSession, file: dict) -> str:
    if "document_id" not in file:
        return file["path"]
    document = await session.get(ResultDocument, uuid.UUID(file["document_id"]))
    path = getattr(document, f"{file.get('kind', 'pdf')}_path", None) if document else None
    if document is None or document.needs_render or not path:
        raise ChannelError("Berkas belum siap")
    return path


async def _send_file(session: AsyncSession, channel: Channel, message: WaMessage) -> str:
    file = message.attachment
    try:
        path = await _path(session, file)
        data = await asyncio.to_thread(storage.path_of(path).read_bytes)
    except (OSError, KeyError) as exc:
        raise ChannelError(f"Berkas tidak ditemukan: {type(exc).__name__}") from exc
    return await channel.send_file(
        message.phone, data, file.get("file_name", "berkas"), file.get("media", ""), message.body
    )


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
