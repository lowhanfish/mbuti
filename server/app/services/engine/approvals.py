"""Memutuskan persetujuan: satu jalur untuk aplikasi web dan WhatsApp."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
    UnprocessableEntityException,
)
from app.models import Approval, Membership, ResultDocument, Task
from app.services.engine import app_work, decisions, flow
from app.services.engine.dispatch import enqueue_task
from app.services.engine.views import can_decide

NOT_FOUND = "Permintaan persetujuan tidak ditemukan."


async def apply_decision(
    session: AsyncSession,
    organization_id: uuid.UUID,
    member: Membership,
    approval_id: uuid.UUID,
    decision: str,
    comment: str,
    *,
    channel: str = "web",
    message: str = "",
    phone: str | None = None,
) -> Approval:
    task_id = await session.scalar(
        select(Approval.task_id)
        .join(Task, Task.id == Approval.task_id)
        .where(Approval.id == approval_id, Task.organization_id == organization_id)
    )
    if task_id is None:
        raise NotFoundException(NOT_FOUND)
    # Tugas dikunci lebih dulu agar dua keputusan, atau keputusan dan worker, tidak bertabrakan
    task = await flow.lock_task(session, task_id)
    approval = await session.scalar(
        select(Approval).where(Approval.id == approval_id).execution_options(populate_existing=True)
    )
    if not can_decide(member, approval):
        raise ForbiddenException("Permintaan ini ditujukan kepada orang lain.")
    if approval.status != "pending":
        raise ConflictException("Permintaan ini sudah diputuskan.")
    if approval.reason in ("app", "app_question") and decision == "revise":
        raise UnprocessableEntityException("Persetujuan ini hanya bisa disetujui atau ditolak.")
    if approval.reason == "app_question" and decision == "approved":
        raise UnprocessableEntityException("Jawab pertanyaannya.")
    if decision != "approved" and len(comment) < 5:
        raise UnprocessableEntityException(
            "Tuliskan alasan atau catatan perbaikan (minimal 5 karakter)."
        )
    await decisions.decide(
        session,
        task,
        approval,
        decision,
        comment,
        member,
        channel=channel,
        message=message,
        phone=phone,
    )
    await session.commit()
    follow = approval.follow_up or {}
    if follow.get("type") == "browser_run" and decision == "approved":
        await app_work.enqueue_run(follow["run_id"])
    # Tugas yang selesai lewat persetujuan ini masih perlu nomor dan berkas suratnya
    has_letter = await session.scalar(
        select(ResultDocument.id)
        .where(ResultDocument.task_id == task.id, ResultDocument.kind == "letter")
        .limit(1)
    )
    if task.status in ("queued", "running") or has_letter:
        await enqueue_task(task.id)
    return approval
