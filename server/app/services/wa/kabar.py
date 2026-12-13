"""
Kabar keadaan tugas lewat WhatsApp:

- Sesudah pemilik memutuskan, balasannya menyebut keadaan yang sebenarnya (selesai, diteruskan ke
  siapa, atau masih menunggu apa), bukan kalimat tetap.
- Saat tugas selesai atau berhenti sendiri (gagal, batas biaya), pemilik yang pernah menerima
  permintaan persetujuan untuk tugas itu lewat WhatsApp diberi kabar. Tugas yang dihentikan
  manusia tidak dikabarkan. Isi hasil tidak ikut; hasil tetap hanya dikirim bila diminta.
- Bila tugas selesai karena keputusan yang baru masuk lewat WhatsApp, kabar ke nomor itu sudah
  ada di balasan keputusannya, jadi tidak dikirim dua kali (`session.info["wa_replying_phone"]`).
"""

import uuid

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import (
    Agent,
    Approval,
    ManagerMessage,
    Membership,
    ScheduleRun,
    Task,
    TaskStep,
    User,
    WaNumber,
    WaRequest,
)
from app.services.wa import outbox, tampilan

NOTIFIED = ("completed", "failed", "stopped_budget")
VIEW_HINT = "Ingin membacanya di WhatsApp? Balas _kirim hasilnya_."
STATUS_TEXT = {
    "queued": "antre",
    "running": "sedang berjalan",
    "waiting_approval": "menunggu keputusan",
    "completed": "selesai",
    "failed": "berhenti (gagal)",
    "cancelled": "dihentikan",
    "stopped_budget": "berhenti karena batas biaya",
}
STEP_TEXT = {
    "queued": "antre",
    "running": "sedang bekerja",
    "done": "selesai",
    "revise_requested": "diminta revisi",
    "failed": "gagal",
    "skipped": "dilewati",
}
KIND_TEXT = {"work": "mengerjakan", "review": "memeriksa", "consult": "dikonsultasi"}


def task_link(task: Task) -> str:
    return settings.app_link(f"/admin/tugas/{task.id}")


async def _names(session: AsyncSession, steps: list[TaskStep]) -> list[str]:
    names: list[str] = []
    for step in steps:
        agent = await session.get(Agent, step.agent_id) if step.agent_id else None
        if agent and agent.name not in names:
            names.append(agent.name)
    return names


async def _steps(session: AsyncSession, task: Task, statuses: tuple[str, ...]) -> list[TaskStep]:
    return list(
        await session.scalars(
            select(TaskStep)
            .where(TaskStep.task_id == task.id, TaskStep.status.in_(statuses))
            .order_by(TaskStep.created_at)
        )
    )


async def progress(session: AsyncSession, task: Task) -> str:
    """Keadaan tugas dan langkahnya, untuk diskusi dengan role."""
    lines = [f"Keadaan tugas sekarang: {STATUS_TEXT.get(task.status, task.status)}."]
    for step in await _steps(session, task, tuple(STEP_TEXT)):
        agent = await session.get(Agent, step.agent_id) if step.agent_id else None
        lines.append(
            f"- {agent.name if agent else '?'} {KIND_TEXT.get(step.kind, step.kind)}: "
            f"{STEP_TEXT.get(step.status, step.status)}"
        )
    return "\n".join(lines)


async def after_decision(session: AsyncSession, task: Task, member: Membership) -> str:
    """Apa yang terjadi sesudah keputusan, dalam satu atau dua kalimat."""
    await session.flush()
    if task.status == "completed":
        worked = await _names(session, await _steps(session, task, ("done",)))
        who = f" Yang bekerja: {', '.join(worked)}." if worked else ""
        return (
            f"Tugas selesai.{who} Hasilnya ada di aplikasi: {task_link(task)}, atau balas "
            "_kirim hasilnya_."
        )
    if task.status in ("failed", "stopped_budget", "cancelled"):
        return f"Tugas {STATUS_TEXT[task.status]}. Rinciannya di aplikasi: {task_link(task)}"
    working = await _names(session, await _steps(session, task, ("queued", "running")))
    if working:
        return f"Diteruskan ke {', '.join(working)}."
    if task.pending_routes:
        return "Diteruskan ke langkah berikutnya."
    mine = [
        r.code
        for r in await session.scalars(
            select(WaRequest)
            .where(
                WaRequest.task_id == task.id,
                WaRequest.member_id == member.id,
                WaRequest.status == "open",
            )
            .order_by(WaRequest.created_at)
        )
    ]
    if mine:
        return f"Masih menunggu keputusan Anda: {', '.join(mine)}."
    others = list(
        await session.scalars(
            select(User.full_name)
            .join(Membership, Membership.user_id == User.id)
            .join(Approval, Approval.requested_from_member_id == Membership.id)
            .where(Approval.task_id == task.id, Approval.status == "pending")
        )
    )
    if others:
        return f"Menunggu keputusan {', '.join(dict.fromkeys(others))}."
    return "Pekerjaan diteruskan."


async def on_task_finished(session: AsyncSession, task: Task, status: str, reason: str) -> None:
    """Kabar ke pemilik yang terlibat lewat WhatsApp saat tugas selesai atau berhenti sendiri."""
    if status not in NOTIFIED:
        return
    replying = session.info.get("wa_replying_phone")
    latest: dict = {}
    for request in await session.scalars(
        select(WaRequest)
        .where(WaRequest.task_id == task.id, WaRequest.number_id.is_not(None))
        .order_by(WaRequest.created_at)
    ):
        latest[(request.member_id, request.number_id)] = request
    # Tugas yang diminta lewat manajer di WhatsApp dikabarkan ke nomor itu
    ordered = []
    # Begitu juga putaran tugas rutin yang disetujui lewat nomor itu
    routine = await session.scalar(
        select(ScheduleRun.schedule_id).where(ScheduleRun.task_id == task.id).limit(1)
    )
    asked = ManagerMessage.proposal["task_id"].astext == str(task.id)
    if routine:
        asked = or_(asked, ManagerMessage.proposal["routine"]["schedule_id"].astext == str(routine))
    for message in await session.scalars(
        select(ManagerMessage).where(
            ManagerMessage.organization_id == task.organization_id,
            asked,
            ManagerMessage.proposal["number_id"].astext.is_not(None),
        )
    ):
        number_id = uuid.UUID(message.proposal["number_id"])
        if (message.member_id, number_id) not in latest and number_id not in ordered:
            ordered.append(number_id)
    if not latest and not ordered:
        return
    worked = await _names(session, await _steps(session, task, ("done",)))
    job = tampilan.field("Pekerjaan", task.title[:80])
    if status == "completed":
        title, hint = "Tugas selesai", [VIEW_HINT]
        blocks = [
            [job, tampilan.field("Yang bekerja", ", ".join(worked))],
            ["Hasilnya ada di aplikasi:", task_link(task)],
        ]
    else:
        title, hint = "Tugas berhenti", []
        blocks = [
            [job, tampilan.field("Alasan", reason[:200])],
            ["Rinciannya di aplikasi:", task_link(task)],
        ]
    text = tampilan.notice(title, *blocks, hint)
    for number_id in ordered:
        number = await session.get(WaNumber, number_id)
        if number is None or number.status != "verified" or number.phone == replying:
            continue
        # Hasil hanya bisa diminta lewat pekerjaan berkode K; di sini cukup tautannya
        outbox.queue(session, task.organization_id, number.phone, tampilan.notice(title, *blocks))
    for request in latest.values():
        number = await session.get(WaNumber, request.number_id)
        if number is None or number.status != "verified" or number.phone == replying:
            continue
        outbox.queue(session, task.organization_id, number.phone, text, request_id=request.id)
