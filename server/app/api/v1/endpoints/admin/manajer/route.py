"""/api/v1/admin/manajer (kontrak 25)."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember, get_current_member, get_db, limited
from app.api.v1.common import ApiResponse
from app.api.v1.endpoints.admin.manajer.schema import MessageItem, MessageRequest, ProposalInfo
from app.services.manager import chat, notices

router = APIRouter(prefix="/manajer", tags=["Manajer"])


async def _conversation(
    session: AsyncSession, member: CurrentMember
) -> ApiResponse[list[MessageItem]]:
    """Seluruh percakapan, agar status usulan lama di layar ikut diperbarui."""
    rows = await chat.history(session, member)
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
    items += [MessageItem(**n) for n in await notices.collect(session, member, rows)]
    return ApiResponse(data=sorted(items, key=lambda item: item.created_at))


@router.get("/pesan", response_model=ApiResponse[list[MessageItem]])
async def read_messages(
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
):
    return await _conversation(session, member)


@router.post(
    "/pesan",
    response_model=ApiResponse[list[MessageItem]],
    dependencies=[limited("manajer", "RATE_MANAGER_PER_MINUTE")],
)
async def send_message(
    body: MessageRequest,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
):
    await chat.send(session, member, body.text)
    return await _conversation(session, member)


@router.post(
    "/usulan/{message_id}/setujui",
    response_model=ApiResponse[list[MessageItem]],
    dependencies=[limited("tugas", "RATE_TASK_PER_MINUTE")],
)
async def approve(
    message_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
):
    await chat.approve(session, member, message_id)
    return await _conversation(session, member)


@router.post("/usulan/{message_id}/batal", response_model=ApiResponse[list[MessageItem]])
async def cancel(
    message_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
):
    await chat.cancel(session, member, message_id)
    return await _conversation(session, member)
