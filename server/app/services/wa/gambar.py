"""
Gambar yang dikirim lewat WhatsApp. Saat ini satu kegunaan: menjadi kop surat organisasi, dengan
hak yang sama seperti mengunggahnya di Pengaturan Persuratan (pemilik atau admin). Balasannya selalu
mengatakan apa adanya; gambar tidak pernah dianggap diterima bila tidak dipakai.
"""

import asyncio
import datetime
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.api.v1.endpoints.admin.surat import settings as surat
from app.core.exceptions import AppException
from app.models import Membership, ResultDocument, Task, User, WaMessage, WaRequest
from app.models.base import utcnow
from app.services import audit
from app.services.knowledge import storage
from app.services.letters import documents
from app.services.wa.channel import Inbound

# Gambar yang baru dikirim masih bisa ditunjuk ("jadikan kop") selama ini
FRESH = datetime.timedelta(minutes=30)
HEAD_WORDS = re.compile(r"\b(kop|logo)(nya)?\b", re.IGNORECASE)
USE_WORDS = re.compile(r"\b(jadikan|pakai|pasang|gunakan|ganti)(kan)?\b", re.IGNORECASE)
NOT_WORDS = re.compile(r"\b(jangan|bukan|tidak|gak|nggak)\b", re.IGNORECASE)
HOW = "Balas *jadikan kop* untuk memasangnya sebagai kop surat organisasi."
UNREADABLE = {
    "too_large": "Gambarnya terlalu besar (maksimal 2 MB). Kirim yang lebih kecil.",
    "failed": "Gambarnya gagal diterima. Coba kirim sekali lagi.",
    "other": (
        "Berkas, suara, video, dan stiker belum bisa dibaca lewat WhatsApp. Unggah di aplikasi web."
    ),
}


def _wants_head(text: str) -> bool:
    return bool(HEAD_WORDS.search(text)) and not NOT_WORDS.search(text)


def keep(organization_id, inbound: Inbound) -> dict | None:
    """Simpan gambar masuk; dicatat pada pesannya agar bisa ditunjuk sesudahnya."""
    if not inbound.image:
        return None
    kind = "png" if inbound.image.startswith(b"\x89PNG") else "jpg"
    return {"path": storage.save(organization_id, kind, inbound.image)}


async def handle(
    session: AsyncSession, member: Membership, inbound: Inbound, message: WaMessage
) -> tuple[str, str] | None:
    """Balasan untuk gambar atau perintah memasang gambar; None bila pesannya bukan itu."""
    if inbound.media and inbound.media != "image":
        return UNREADABLE.get(inbound.media, UNREADABLE["other"]), "media"
    if inbound.media == "image":
        if not _wants_head(inbound.text):
            return f"Gambar diterima. {HOW} Lampiran tugas lewat WhatsApp belum bisa.", "media"
        stored = message.attachment
    else:
        if not (_wants_head(inbound.text) and USE_WORDS.search(inbound.text)):
            return None
        earlier = await session.scalar(
            select(WaMessage)
            .where(
                WaMessage.phone == message.phone,
                WaMessage.direction == "in",
                WaMessage.attachment["path"].astext.is_not(None),
                WaMessage.created_at >= utcnow() - FRESH,
            )
            .order_by(WaMessage.created_at.desc())
            .limit(1)
        )
        if earlier is None:
            return None
        stored = earlier.attachment
    return await _set_letterhead(session, member, stored)


async def _set_letterhead(
    session: AsyncSession, member: Membership, stored: dict | None
) -> tuple[str, str]:
    if member.access_role not in ("owner", "admin"):
        return "Kop surat hanya bisa diganti pemilik atau admin organisasi.", "refused"
    if not stored:
        return UNREADABLE["failed"], "media"
    data = await asyncio.to_thread(storage.path_of(stored["path"]).read_bytes)
    who = CurrentMember(await session.get(User, member.user_id), member)
    organization_id = who.organization_id
    try:
        await surat.save_letterhead(session, who, data, "")
    except AppException as exc:
        await session.rollback()
        await session.refresh(member)
        return exc.message, "refused"
    audit.add_entry(
        session,
        action="surat.kop",
        organization_id=organization_id,
        user=who.user,
        target="Kop surat diganti lewat WhatsApp",
    )
    await session.commit()

    # Surat yang masih menunggu keputusan dibuat ulang dengan kop yang baru
    waiting = list(
        await session.execute(
            select(ResultDocument.id, WaRequest.code)
            .join(Task, Task.id == ResultDocument.task_id)
            .join(WaRequest, (WaRequest.task_id == Task.id) & (WaRequest.status == "open"))
            .where(
                ResultDocument.organization_id == organization_id,
                ResultDocument.kind == "letter",
                ResultDocument.format_id.is_not(None),
                WaRequest.member_id == member.id,
            )
        )
    )
    codes = []
    for document_id, code in waiting:
        document = await session.get(ResultDocument, document_id)
        document.needs_render = True
        await session.commit()
        await documents.render_files(session, document)
        codes.append(code)
    reply = (
        "Gambar dipasang sebagai kop surat organisasi. Gambarnya dipakai utuh sebagai kop: bila "
        "isinya hanya logo, nama dan alamat instansi tidak ikut tercetak di kop."
    )
    if codes:
        reply += "".join(f"\nSurat {c} dibuat ulang; lihat dengan #LIHAT-{c}." for c in codes)
    return reply, "media"
