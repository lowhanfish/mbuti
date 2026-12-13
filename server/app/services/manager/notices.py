"""
Kabar tugas di percakapan manajer: menunggu persetujuan dan hasil akhirnya. Disusun dari keadaan
tugas saat halaman dibaca, tidak disimpan, sehingga keputusan lewat WhatsApp pun ikut tampil.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.models import Agent, Approval, ManagerMessage, ScheduleRun, Task, TaskStep

LIMIT = 20
PROPOSALS = 200
ENDED = {
    "completed": "Tugas selesai",
    "failed": "Tugas berhenti (gagal)",
    "stopped_budget": "Tugas berhenti karena batas biaya",
    "cancelled": "Tugas dihentikan",
}


async def collect(session: AsyncSession, member: CurrentMember) -> list[dict]:
    """Kabar untuk tugas yang dibuat dari percakapan ini, termasuk putaran tugas rutinnya."""
    # Dari seluruh percakapan, bukan hanya yang sedang tampil: tugas rutin terus berkabar
    # walau persetujuannya sudah lama tergulir
    proposals = await session.scalars(
        select(ManagerMessage.proposal)
        .where(
            ManagerMessage.member_id == member.membership.id,
            ManagerMessage.proposal.is_not(None),
        )
        .order_by(ManagerMessage.created_at.desc())
        .limit(PROPOSALS)
    )
    task_ids, schedule_ids = set(), set()
    for proposal in proposals:
        if proposal.get("task_id"):
            task_ids.add(proposal["task_id"])
        if schedule_id := (proposal.get("routine") or {}).get("schedule_id"):
            schedule_ids.add(schedule_id)
    if schedule_ids:
        runs = await session.scalars(
            select(ScheduleRun.task_id)
            .where(ScheduleRun.schedule_id.in_(schedule_ids), ScheduleRun.task_id.is_not(None))
            .order_by(ScheduleRun.created_at.desc())
            .limit(LIMIT)
        )
        task_ids.update(str(i) for i in runs)
    if not task_ids:
        return []
    tasks = list(
        await session.scalars(
            select(Task)
            .where(Task.organization_id == member.organization_id, Task.id.in_(task_ids))
            .order_by(Task.created_at.desc())
            .limit(LIMIT)
        )
    )
    titles = {t.id: t.title for t in tasks}
    found = [
        _notice(
            f"persetujuan-{approval.id}",
            f"Menunggu persetujuan Anda: {titles[approval.task_id]}. {approval.question}",
            f"/admin/persetujuan?id={approval.id}",
            "Lihat dan putuskan",
            approval.created_at,
        )
        for approval in await session.scalars(
            select(Approval).where(
                Approval.task_id.in_(titles),
                Approval.status == "pending",
                Approval.requested_from_member_id == member.membership.id,
            )
        )
    ]
    for task in tasks:
        if task.status not in ENDED:
            continue
        names = await session.scalars(
            select(Agent.name)
            .join(TaskStep, TaskStep.agent_id == Agent.id)
            .where(TaskStep.task_id == task.id, TaskStep.status == "done")
            .order_by(TaskStep.created_at)
        )
        worked = ", ".join(dict.fromkeys(names))
        body = f"{ENDED[task.status]}: {task.title}."
        if task.status == "completed" and worked:
            body += f" Yang bekerja: {worked}."
        found.append(
            _notice(
                f"tugas-{task.id}",
                body,
                f"/admin/tugas/{task.id}",
                "Lihat hasil" if task.status == "completed" else "Lihat rincian",
                task.completed_at or task.updated_at,
            )
        )
    return found


def _notice(key: str, body: str, link: str, label: str, at) -> dict:
    return {
        "id": key,
        "direction": "out",
        "body": body,
        "proposal": None,
        "link": link,
        "link_label": label,
        "created_at": at,
    }
