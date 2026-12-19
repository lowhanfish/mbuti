"""/api/v1/admin/manajer (kontrak 25)."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember, get_current_member, get_db, limited
from app.api.v1.endpoints.admin.manajer.schema import (
    Conversation,
    MessageItem,
    MessageRequest,
    ProposalInfo,
    SkillFileRequest,
)
from app.services.manager import chat, notices

PAGE, MAX_PAGE = 30, 1000

router = APIRouter(prefix="/manajer", tags=["Manajer"])


def page(limit: Annotated[int, Query()] = PAGE) -> int:
    """Banyaknya pesan terakhir yang diminta."""
    return min(max(limit, 1), MAX_PAGE)


async def _conversation(session: AsyncSession, member: CurrentMember, limit: int) -> Conversation:
    """Pesan terakhir beserta kabar tugas, agar status usulan di layar ikut diperbarui."""
    rows = await chat.history(session, member, limit + 1)
    has_more = len(rows) > limit
    rows = rows[-limit:]
    items = [
        MessageItem(
            id=str(m.id),
            direction=m.direction,
            body=m.body,
            proposal=ProposalInfo(**m.proposal) if m.proposal else None,
            created_at=m.created_at,
        )
        for m in rows
    ]
    # Kabar yang lebih lama dari halaman ini menyusul bersama pesan lamanya
    items += [
        MessageItem(**n)
        for n in await notices.collect(session, member)
        if not has_more or n["created_at"] >= rows[0].created_at
    ]
    return Conversation(data=sorted(items, key=lambda item: item.created_at), has_more=has_more)


@router.get("/pesan", response_model=Conversation)
async def read_messages(
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
    limit: int = Depends(page),
):
    return await _conversation(session, member, limit)


@router.post(
    "/pesan",
    response_model=Conversation,
    dependencies=[limited("manajer", "RATE_MANAGER_PER_MINUTE")],
)
async def send_message(
    body: MessageRequest,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
    limit: int = Depends(page),
):
    await chat.send(session, member, body.text)
    return await _conversation(session, member, limit)


@router.post(
    "/skill",
    response_model=Conversation,
    dependencies=[limited("manajer", "RATE_MANAGER_PER_MINUTE")],
)
async def send_skill(
    body: SkillFileRequest,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
    limit: int = Depends(page),
):
    await chat.offer_skill(session, member, body.filename, body.content, body.note)
    return await _conversation(session, member, limit)


@router.post(
    "/usulan/{message_id}/setujui",
    response_model=Conversation,
    dependencies=[limited("tugas", "RATE_TASK_PER_MINUTE")],
)
async def approve(
    message_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
    limit: int = Depends(page),
):
    await chat.approve(session, member, message_id)
    return await _conversation(session, member, limit)


@router.post("/usulan/{message_id}/batal", response_model=Conversation)
async def cancel(
    message_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
    limit: int = Depends(page),
):
    await chat.cancel(session, member, message_id)
    return await _conversation(session, member, limit)
