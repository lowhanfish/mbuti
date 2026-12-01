"""
Kerja langsung di aplikasi di dalam tugas (E4d, kontrak API bagian 24).

Langkah kerja role pertama tidak memanggil model dari dokumen, melainkan membuat satu putaran
peramban. Hasil putaran itu menjadi hasil langkahnya.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, BrowserRun, Membership, Task, TaskStep, VaultAccount
from app.models.browser.flow import ACTIVE_RUN_STATUSES
from app.models.tugas.task import OPEN_STATUSES
from app.services.browser import accounts
from app.services.engine import flow as engine

GONE = "Akun brankas yang dipilih sudah dihapus atau bukan milik role ini."
MAX_COMMAND = 4500
MAX_MATERIAL = 4000
HIDDEN = (
    "Hasil ini memuat isi aplikasi. Hanya penanggung jawab role, pemilik, atau admin yang "
    "dapat melihatnya."
)


async def availability(
    session: AsyncSession, organization_id: uuid.UUID, agent: Agent, account_id: str
) -> VaultAccount | str:
    """Akun role ini yang bisa dipakai sekarang, atau alasan mengapa tidak."""
    try:
        wanted = uuid.UUID(str(account_id))
    except ValueError:
        return GONE
    account = await session.get(VaultAccount, wanted, populate_existing=True)
    if account is None or account.organization_id != organization_id:
        return GONE
    if account.agent_id != agent.id:
        return GONE
    responsible = (
        await session.get(Membership, agent.owner_member_id) if agent.owner_member_id else None
    )
    return accounts.problem(account, agent, responsible) or account


def applies(task: Task, step: TaskStep) -> bool:
    """Pengerjaan ulang sesudah revisi juga dilakukan di aplikasi."""
    return bool(task.app) and step.kind == "work" and step.agent_id == task.entry_agent_id


async def active_run(session: AsyncSession, step_id: uuid.UUID) -> uuid.UUID | None:
    return await session.scalar(
        select(BrowserRun.id)
        .where(BrowserRun.step_id == step_id, BrowserRun.status.in_(ACTIVE_RUN_STATUSES))
        .limit(1)
    )


def new_run(task: Task, step: TaskStep, account: VaultAccount, material: str) -> BrowserRun:
    command = "\n".join(part for part in (task.title, task.brief) if part)
    return BrowserRun(
        id=uuid.uuid4(),
        organization_id=task.organization_id,
        flow_id=None,
        agent_id=step.agent_id,
        account_id=account.id,
        task_id=task.id,
        step_id=step.id,
        mode="live",
        status="queued",
        flow_version=0,
        inputs={"perintah": command[:MAX_COMMAND], "bahan": material[:MAX_MATERIAL]},
        outputs=[],
        created_by_member_id=task.created_by_member_id,
    )


async def sync(session: AsyncSession, task: Task | None, run: BrowserRun) -> None:
    """Keadaan putaran yang belum berhasil diteruskan ke tugasnya. Tugas harus sudah dikunci."""
    # Diimpor di sini: mesin eksekusi mengimpor modul ini
    from app.services.engine.execution import fail_step_in

    if task is None or task.status not in OPEN_STATUSES or run.step_id is None:
        return
    step = await session.get(TaskStep, run.step_id)
    if step is None or step.status != "running":
        return
    if run.status == "waiting_otp":
        engine.log(
            session,
            task,
            "app_waiting",
            "Aplikasi menunggu kode OTP. Buka putarannya untuk memasukkan kode.",
            step.id,
        )
    elif run.status in ("failed", "needs_repair", "stopped"):
        await fail_step_in(
            session, task, step, f"kerja di aplikasi tidak selesai: {run.message}", "app_error"
        )


async def hidden_from(
    session: AsyncSession, task: Task, access_role: str, member_id: uuid.UUID
) -> bool:
    """
    Isi akun aplikasi hanya untuk penanggung jawab role pertama (bukan pemantau), pemilik,
    atau admin (kontrak 22.3 dan 24.2).
    """
    if not task.app or access_role in ("owner", "admin"):
        return False
    agent = await session.get(Agent, task.entry_agent_id)
    return access_role == "viewer" or agent.owner_member_id != member_id


async def hide_approvals(
    session: AsyncSession, pairs: list, access_role: str, member_id: uuid.UUID
) -> None:
    """Hasil yang diminta diputuskan bisa mengutip isi aplikasi."""
    for approval, item in pairs:
        task = await session.get(Task, approval.task_id)
        if item.last_output and await hidden_from(session, task, access_role, member_id):
            item.last_output = HIDDEN
