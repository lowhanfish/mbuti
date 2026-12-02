"""/api/v1/admin/akuntabilitas: catatan persetujuan, unduhan, dan peringatan tanggung jawab."""

import datetime

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember, get_current_member, get_db, require_manager
from app.api.v1.common import ApiResponse, parse_id
from app.core.exceptions import NotFoundException
from app.models import Agent, ApprovalRecord, DownloadLog, ResponsibilityAck, Task
from app.services import akuntabilitas
from app.services.engine.views import MANAGERS

router = APIRouter(prefix="/akuntabilitas", tags=["Akuntabilitas"])


class RecordItem(BaseModel):
    id: str
    task_id: str
    task_title: str
    member_name: str
    phone: str | None
    decision: str
    code: str | None
    version: int
    channel: str
    message: str
    shown: dict
    decided_at: datetime.datetime


class DownloadItem(BaseModel):
    id: str
    member_name: str
    kind: str
    file_name: str
    task_id: str | None
    created_at: datetime.datetime


class Responsibility(BaseModel):
    role_name: str
    text: str
    # Hanya penanggung jawab role yang perlu menerimanya
    required: bool
    accepted: bool


@router.get("/persetujuan", response_model=ApiResponse[list[RecordItem]])
async def read_records(
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[list[RecordItem]]:
    query = (
        select(ApprovalRecord, Task.title)
        .join(Task, Task.id == ApprovalRecord.task_id)
        .where(ApprovalRecord.organization_id == member.organization_id)
        .order_by(ApprovalRecord.decided_at.desc())
        .limit(200)
    )
    if member.access_role not in MANAGERS:
        query = query.where(ApprovalRecord.member_id == member.membership.id)
    rows = (await session.execute(query)).all()
    return ApiResponse(
        data=[
            RecordItem(
                id=str(r.ApprovalRecord.id),
                task_id=str(r.ApprovalRecord.task_id),
                task_title=r.title,
                member_name=r.ApprovalRecord.member_name,
                phone=r.ApprovalRecord.phone,
                decision=r.ApprovalRecord.decision,
                code=r.ApprovalRecord.code,
                version=r.ApprovalRecord.version,
                channel=r.ApprovalRecord.channel,
                message=r.ApprovalRecord.message,
                shown=r.ApprovalRecord.shown,
                decided_at=r.ApprovalRecord.decided_at,
            )
            for r in rows
        ]
    )


@router.get("/unduhan", response_model=ApiResponse[list[DownloadItem]])
async def read_downloads(
    member: CurrentMember = Depends(require_manager),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[list[DownloadItem]]:
    rows = await session.scalars(
        select(DownloadLog)
        .where(DownloadLog.organization_id == member.organization_id)
        .order_by(DownloadLog.created_at.desc())
        .limit(200)
    )
    return ApiResponse(
        data=[
            DownloadItem(
                id=str(r.id),
                member_name=r.member_name,
                kind=r.kind,
                file_name=r.file_name,
                task_id=str(r.task_id) if r.task_id else None,
                created_at=r.created_at,
            )
            for r in rows
        ]
    )


async def _role(session: AsyncSession, member: CurrentMember, role_id: str) -> Agent:
    agent = await session.scalar(
        select(Agent).where(
            Agent.id == parse_id(role_id, "Role tidak ditemukan."),
            Agent.organization_id == member.organization_id,
            Agent.deleted_at.is_(None),
        )
    )
    if agent is None:
        raise NotFoundException("Role tidak ditemukan.")
    return agent


@router.get("/role/{role_id}/tanggung-jawab", response_model=ApiResponse[Responsibility])
async def read_responsibility(
    role_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[Responsibility]:
    agent = await _role(session, member, role_id)
    owner = agent.owner_member_id == member.membership.id
    return ApiResponse(
        data=Responsibility(
            role_name=agent.name,
            text=akuntabilitas.responsibility_text(agent.name),
            required=owner,
            accepted=await akuntabilitas.acknowledged(session, member, agent.id),
        )
    )


@router.post("/role/{role_id}/tanggung-jawab", response_model=ApiResponse[Responsibility])
async def accept_responsibility(
    role_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[Responsibility]:
    agent = await _role(session, member, role_id)
    if not await akuntabilitas.acknowledged(session, member, agent.id):
        session.add(
            ResponsibilityAck(
                organization_id=member.organization_id,
                agent_id=agent.id,
                member_id=member.membership.id,
                text_version=akuntabilitas.RESPONSIBILITY_VERSION,
            )
        )
        await session.commit()
    return ApiResponse(
        message="Tercatat.",
        data=Responsibility(
            role_name=agent.name,
            text=akuntabilitas.responsibility_text(agent.name),
            required=agent.owner_member_id == member.membership.id,
            accepted=True,
        ),
    )
