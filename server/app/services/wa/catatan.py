"""Catatan audit persetujuan milik MBUTI sendiri; tidak bergantung pada riwayat WhatsApp."""

import hashlib
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import (
    Approval,
    ApprovalRecord,
    Membership,
    Task,
    TaskStep,
    User,
    WaDelegation,
    WaRequest,
)
from app.models.base import utcnow


async def record_decision(
    session: AsyncSession,
    task: Task,
    approval: Approval,
    member: Membership,
    *,
    channel: str,
    message: str = "",
    shown: dict | None = None,
    phone: str | None = None,
) -> ApprovalRecord:
    """Siapa, apa, versi berapa, kapan, isi pesan, dan apa yang ditampilkan kepadanya."""
    request = await session.scalar(select(WaRequest).where(WaRequest.approval_id == approval.id))
    step = await session.get(TaskStep, approval.step_id) if approval.step_id else None
    version = request.version if request else (step.attempt_no if step else 1)
    if shown is None:
        shown = dict(request.shown) if request and channel == "whatsapp" else {}
    if not shown:
        shown = {
            "question": approval.question,
            "reason": approval.reason,
            "version": version,
            "task": task.title,
            "output_sha256": hashlib.sha256((step.output if step else "").encode()).hexdigest(),
            "output_length": len(step.output) if step else 0,
        }
    name = await session.scalar(select(User.full_name).where(User.id == member.user_id))
    record = ApprovalRecord(
        organization_id=task.organization_id,
        approval_id=approval.id,
        task_id=task.id,
        member_id=member.id,
        member_name=name or "",
        phone=phone,
        decision=approval.status,
        code=request.code if request else None,
        version=version,
        channel=channel,
        message=message[:2000],
        shown=shown,
        decided_at=approval.decided_at or utcnow(),
    )
    session.add(record)
    return record


async def delegated(session: AsyncSession, task_id: uuid.UUID, member_id: uuid.UUID | None) -> bool:
    if member_id is None:
        return False
    return (
        await session.scalar(
            select(WaDelegation.id).where(
                WaDelegation.task_id == task_id, WaDelegation.member_id == member_id
            )
        )
        is not None
    )
