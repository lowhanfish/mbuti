"""
WhatsApp memakai otak yang sama dengan halaman Manajer (PLANNING 0.23l tahap 4): satu riwayat per
orang, usulan yang sama, dan persetujuan yang sama. Di sini hanya penerjemahannya: pesan diteruskan
ke `services.manager.chat`, dan balasannya ditulis untuk WhatsApp.
"""

import datetime
import re
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.core.exceptions import AppException
from app.models import ManagerMessage, Membership, User, WaNumber, WaRequest
from app.models.base import utcnow
from app.services import audit
from app.services.manager import chat
from app.services.wa import permintaan

# Selama ini percakapan dengan manajer dianggap masih berlangsung, dan "ya" pendek masih berlaku
FRESH = datetime.timedelta(minutes=30)
YES = {"ya", "iya", "yes", "ok", "oke", "okay", "boleh", "lanjut", "jalankan", "mulai", "setuju"}
NO = {"batal", "batalkan", "tidak", "jangan", "gak", "nggak", "enggak", "ga", "tak"}
# Balasan konfirmasi harus pendek; kalimat panjang dibaca manajer sebagai pesan biasa
MAX_CONFIRM_WORDS = 4


async def _latest(session: AsyncSession, member_id: uuid.UUID) -> ManagerMessage | None:
    """Balasan manajer terakhir, selama masih segar dan belum didahului permintaan persetujuan."""
    message = await session.scalar(
        select(ManagerMessage)
        .where(
            ManagerMessage.member_id == member_id,
            ManagerMessage.direction == "out",
            ManagerMessage.created_at >= utcnow() - FRESH,
        )
        .order_by(ManagerMessage.created_at.desc())
        .limit(1)
    )
    if message is None:
        return None
    newer = await session.scalar(
        select(WaRequest.id)
        .where(WaRequest.member_id == member_id, WaRequest.created_at > message.created_at)
        .limit(1)
    )
    return None if newer else message


async def talking(session: AsyncSession, member: Membership) -> bool:
    """
    Apakah pesan berikutnya masih lanjutan percakapan dengan manajer. Selagi ada persetujuan yang
    menunggu, hanya usulan manajer yang belum diputuskan yang boleh mengambilnya; selain itu pesan
    dibaca dulu agar "ya" untuk pekerjaan tidak salah alamat.
    """
    message = await _latest(session, member.id)
    if message is None:
        return False
    if (message.proposal or {}).get("status") == "pending":
        return True
    return not await permintaan.open_for_member(session, member.id)


async def confirm(
    session: AsyncSession, number: WaNumber, member: Membership, text: str
) -> tuple[str, str] | None:
    """ "ya" atau "batal" pendek atas usulan yang menunggu, tanpa model. None bila bukan itu."""
    words = set(re.findall(r"[a-z]+", text.lower()))
    if not words or len(words) > MAX_CONFIRM_WORDS or not words & (YES | NO):
        return None
    message = await _latest(session, member.id)
    if message is None or (message.proposal or {}).get("status") != "pending":
        return None
    act = chat.cancel if words & NO else chat.approve
    return await _run(session, number, member, lambda who: act(session, who, str(message.id)))


async def forward(
    session: AsyncSession, number: WaNumber, member: Membership, text: str
) -> tuple[str, str]:
    """Pesan diteruskan ke manajer; balasannya menjadi balasan WhatsApp."""
    return await _run(
        session, number, member, lambda who: chat.send(session, who, text[:4000], number=number)
    )


async def _run(
    session: AsyncSession, number: WaNumber, member: Membership, action
) -> tuple[str, str]:
    who = CurrentMember(await session.get(User, member.user_id), member)
    number_id, member_id = str(number.id), member.id
    before = {m.id: (m.proposal or {}).get("status") for m in await chat.history(session, who)}
    try:
        await action(who)
    except AppException as exc:
        await session.rollback()
        await session.refresh(member)
        return exc.message, "refused"
    rows = await chat.history(session, who)
    replies = []
    for row in rows:
        status = (row.proposal or {}).get("status")
        if row.id not in before and status == "pending":
            # Kabar selesainya tugas dikirim ke nomor tempat usulannya disampaikan
            row.proposal = {**row.proposal, "number_id": number_id}
        if status == "done" and before.get(row.id) == "pending":
            row.proposal = {**row.proposal, "number_id": number_id}
            audit.add_entry(
                session,
                action="tugas.buat",
                organization_id=who.organization_id,
                user=who.user,
                target=f"{row.proposal['title'][:120]} lewat WhatsApp",
            )
        if row.id not in before and row.direction == "out" and row.member_id == member_id:
            replies.append(_render(row))
    return "\n\n".join(replies) or chat.BUSY, "manager"


def _render(message: ManagerMessage) -> str:
    """Usulan ditulis lengkap, karena di WhatsApp tidak ada kartunya."""
    proposal = message.proposal or {}
    if proposal.get("status") != "pending":
        return message.body
    lines = [message.body, "", f"*{proposal['title']}*"]
    if proposal["brief"]:
        lines.append(f"Arahan: {proposal['brief'][:600]}")
    lines += [f"{i['label']}: {i['value'][:200]}" for i in proposal["inputs"]]
    if proposal["new_roles"]:
        lines.append("Role baru:")
        lines += [f"- {r['name']}, {r['title']}" for r in proposal["new_roles"]]
    if proposal["steps"]:
        lines.append("Alur:")
        lines += [
            f"{n}. {s['name']} {'memeriksa' if s.get('action') == 'review' else 'mengerjakan'}"
            for n, s in enumerate(proposal["steps"], start=1)
        ]
        if proposal["final_approval"]:
            lines.append(f"{len(proposal['steps']) + 1}. Anda menyetujui hasil akhirnya")
    else:
        lines.append(f"Dikerjakan: {proposal['agent_name']}, {proposal['agent_title']}")
    lines += ["", "Balas *ya* untuk memulai, *batal* untuk membatalkan, atau tulis perbaikannya."]
    return "\n".join(lines)
