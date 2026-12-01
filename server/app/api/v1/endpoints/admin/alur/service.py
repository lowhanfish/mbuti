"""Aturan kerja di aplikasi: siapa yang boleh melihat dan memutuskan."""

import uuid
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import MANAGERS, CurrentMember
from app.api.v1.common import parse_id
from app.api.v1.endpoints.admin.alur import schema
from app.api.v1.endpoints.admin.alur.files import file_items
from app.core import encryption
from app.core.exceptions import ConflictException, ForbiddenException, NotFoundException
from app.models import (
    Agent,
    AppFile,
    AppNote,
    AppPath,
    BrowserRun,
    BrowserRunEvent,
    Membership,
    Task,
    User,
    VaultAccount,
)
from app.models.base import utcnow
from app.models.browser.flow import ACTIVE_RUN_STATUSES
from app.services.browser import accounts, evidence, records
from app.services.browser.steps import describe
from app.services.engine import app_work, decisions
from app.services.engine.dispatch import enqueue_task
from app.services.knowledge import storage

ROLE_NOT_FOUND = "Role tidak ditemukan."
RUN_NOT_FOUND = "Putaran tidak ditemukan."
NO_ACCESS = (
    "Hanya penanggung jawab role, pemilik, atau admin yang dapat mengatur kerja di aplikasi."
)


@dataclass
class Scope:
    member: CurrentMember
    agent: Agent
    responsible: Membership | None

    @property
    def can_manage(self) -> bool:
        if self.member.access_role in MANAGERS:
            return True
        return self.member.access_role != "viewer" and self.is_responsible

    @property
    def is_responsible(self) -> bool:
        return self.responsible is not None and self.responsible.id == self.member.membership.id

    def require_manage(self) -> None:
        if not self.can_manage:
            raise ForbiddenException(NO_ACCESS)


async def _scope(session: AsyncSession, member: CurrentMember, agent_id: uuid.UUID) -> Scope:
    agent = await session.scalar(
        select(Agent).where(
            Agent.id == agent_id,
            Agent.organization_id == member.organization_id,
            Agent.deleted_at.is_(None),
        )
    )
    if agent is None:
        raise NotFoundException(ROLE_NOT_FOUND)
    responsible = (
        await session.get(Membership, agent.owner_member_id) if agent.owner_member_id else None
    )
    return Scope(member, agent, responsible)


async def _names(session: AsyncSession, member_ids: set) -> dict:
    wanted = {i for i in member_ids if i}
    if not wanted:
        return {}
    rows = await session.execute(
        select(Membership.id, User.full_name)
        .join(User, User.id == Membership.user_id)
        .where(Membership.id.in_(wanted))
    )
    return dict(rows.all())


async def read_accounts(
    session: AsyncSession, member: CurrentMember, role_id: str
) -> schema.AccountList:
    """Akun brankas role yang bisa dipilih untuk bekerja di aplikasi."""
    scope = await _scope(session, member, parse_id(role_id, ROLE_NOT_FOUND))
    found = await session.scalars(
        select(VaultAccount)
        .where(VaultAccount.agent_id == scope.agent.id)
        .order_by(VaultAccount.name, VaultAccount.id)
    )
    return schema.AccountList(
        accounts=[
            schema.AccountOption(
                id=str(account.id),
                name=account.name,
                locked=accounts.problem(account, scope.agent, scope.responsible) is not None,
            )
            for account in found
        ],
        can_manage=scope.can_manage,
    )


def _shot_url(run_id: object, no: int) -> str:
    return f"/api/v1/admin/alur-jalan/{run_id}/bukti/{no}"


async def _run(
    session: AsyncSession, member: CurrentMember, run_id: str, *, lock: bool = False
) -> tuple[Scope, BrowserRun]:
    wanted = parse_id(run_id, RUN_NOT_FOUND)
    # Putaran alur lama (sebelum dilebur) tidak dibuka lagi
    run = await session.scalar(
        select(BrowserRun).where(
            BrowserRun.id == wanted,
            BrowserRun.organization_id == member.organization_id,
            BrowserRun.mode == "live",
        )
    )
    if run is None:
        raise NotFoundException(RUN_NOT_FOUND)
    if lock:
        # Tugas pemiliknya ikut terkunci, lebih dulu daripada putarannya
        _, run = await records.lock_run_and_task(session, wanted)
    return await _scope(session, member, run.agent_id), run


async def _run_detail(session: AsyncSession, scope: Scope, run: BrowserRun) -> schema.RunDetail:
    events = list(
        await session.scalars(
            select(BrowserRunEvent)
            .where(BrowserRunEvent.run_id == run.id)
            .order_by(BrowserRunEvent.no)
        )
    )
    people = await _names(session, {run.created_by_member_id})
    sees = scope.can_manage
    pending = None
    if sees and run.pending:
        shot = run.pending.get("shot")
        pending = schema.RunPending(
            kind=run.pending["kind"],
            question=run.pending["question"],
            values=run.pending.get("values", []),
            choices=run.pending.get("choices", []),
            screenshot_url=_shot_url(run.id, shot) if shot else None,
            expires_at=run.pending.get("expires_at"),
        )
    account = await session.get(VaultAccount, run.account_id) if run.account_id else None
    # Bahan dari langkah lain hanya untuk model, tidak ditampilkan
    command = run.inputs.get("perintah", "")
    return schema.RunDetail(
        id=str(run.id),
        status=run.status,
        message=run.message,
        task_id=str(run.task_id),
        app_name=account.name if account else "Aplikasi",
        role_id=str(scope.agent.id),
        role_name=scope.agent.name,
        created_by_name=people.get(run.created_by_member_id, "Sistem"),
        created_at=run.created_at,
        finished_at=run.finished_at,
        inputs=[schema.NamedValue(label="Perintah", value=command)] if sees else [],
        events=[
            schema.RunEvent(
                no=e.no,
                step_no=e.step_no,
                message=e.message,
                status=e.status,
                screenshot_url=_shot_url(run.id, e.no) if sees and e.has_screenshot else None,
                created_at=e.created_at,
            )
            for e in events
        ],
        outputs=run.outputs if sees else [],
        pending=pending,
        files=await file_items(session, AppFile.run_id == run.id) if sees else [],
        can_decide=sees,
    )


async def read_run(session: AsyncSession, member: CurrentMember, run_id: str):
    return await _run_detail(session, *await _run(session, member, run_id))


async def decide(
    session: AsyncSession, member: CurrentMember, run_id: str, decision: str
) -> tuple[schema.RunDetail, str | None]:
    """Sama dengan memutuskan persetujuan tugasnya, termasuk jejak dan akibatnya."""
    scope, run = await _run(session, member, run_id, lock=True)
    scope.require_manage()
    if run.status != "waiting_approval":
        raise ConflictException("Putaran ini tidak sedang menunggu persetujuan.")
    task = await session.get(Task, run.task_id)
    approval = await app_work.pending_approval(session, task.id, run.id)
    if approval is None:
        raise ConflictException(app_work.NOT_WAITING)
    comment = "" if decision == "approved" else "Ditolak dari halaman putaran."
    await decisions.decide(session, task, approval, decision, comment, scope.member.membership)
    await session.commit()
    queued = str(run.id) if decision == "approved" else None
    return await _run_detail(session, scope, run), queued


async def answer(
    session: AsyncSession, member: CurrentMember, run_id: str, choice: int | None, text: str
) -> tuple[schema.RunDetail, str]:
    scope, run = await _run(session, member, run_id, lock=True)
    scope.require_manage()
    if run.status != "waiting_answer":
        raise ConflictException("Putaran ini tidak sedang menunggu jawaban.")
    task = await session.get(Task, run.task_id)
    approval = await app_work.pending_approval(session, task.id, run.id)
    await app_work.answer(session, task, run, approval, choice, text, member.membership)
    await session.commit()
    return await _run_detail(session, scope, run), str(run.id)


async def _notes(session: AsyncSession, *filters) -> list[schema.NoteItem]:
    rows = (
        await session.execute(
            select(AppNote, VaultAccount.name)
            .join(VaultAccount, VaultAccount.id == AppNote.account_id)
            .where(*filters)
            .order_by(AppNote.updated_at.desc(), AppNote.id)
        )
    ).all()
    people = await _names(session, {row.AppNote.answered_by_member_id for row in rows})
    return [
        schema.NoteItem(
            id=str(note.id),
            account_id=str(note.account_id),
            account_name=account,
            kind=note.kind,
            text=note.text,
            answered_by_name=people.get(note.answered_by_member_id, ""),
            updated_at=note.updated_at,
        )
        for note, account in rows
    ]


async def read_notes(
    session: AsyncSession, member: CurrentMember, role_id: str
) -> list[schema.NoteItem]:
    scope = await _scope(session, member, parse_id(role_id, "Role tidak ditemukan."))
    scope.require_manage()
    return await _notes(session, AppNote.agent_id == scope.agent.id)


async def _note(session: AsyncSession, member: CurrentMember, note_id: str) -> AppNote:
    missing = "Catatan tidak ditemukan."
    note = await session.scalar(
        select(AppNote).where(
            AppNote.id == parse_id(note_id, missing),
            AppNote.organization_id == member.organization_id,
        )
    )
    if note is None:
        raise NotFoundException(missing)
    (await _scope(session, member, note.agent_id)).require_manage()
    return note


async def update_note(
    session: AsyncSession, member: CurrentMember, note_id: str, text: str
) -> schema.NoteItem:
    note = await _note(session, member, note_id)
    if note.kind != "how":
        raise ConflictException("Fungsi tombol tidak bisa diubah; hapus agar ditanyakan lagi.")
    note.text = text
    note.answered_by_member_id = member.membership.id
    note.updated_at = utcnow()
    await session.commit()
    return (await _notes(session, AppNote.id == note.id))[0]


async def delete_note(session: AsyncSession, member: CurrentMember, note_id: str) -> None:
    await session.delete(await _note(session, member, note_id))
    await session.commit()


async def read_paths(
    session: AsyncSession, member: CurrentMember, role_id: str
) -> list[schema.PathItem]:
    scope = await _scope(session, member, parse_id(role_id, "Role tidak ditemukan."))
    scope.require_manage()
    rows = await session.execute(
        select(AppPath, VaultAccount.name)
        .join(VaultAccount, VaultAccount.id == AppPath.account_id)
        .where(AppPath.agent_id == scope.agent.id)
        .order_by(AppPath.updated_at.desc(), AppPath.id)
    )
    return [
        schema.PathItem(
            id=str(path.id),
            account_id=str(path.account_id),
            account_name=account,
            command=path.command,
            steps=[describe(step) for step in path.steps],
            successful_runs=path.successful_runs,
            updated_at=path.updated_at,
        )
        for path, account in rows
    ]


async def delete_path(session: AsyncSession, member: CurrentMember, path_id: str) -> None:
    missing = "Jalan pintas tidak ditemukan."
    path = await session.scalar(
        select(AppPath).where(
            AppPath.id == parse_id(path_id, missing),
            AppPath.organization_id == member.organization_id,
        )
    )
    if path is None:
        raise NotFoundException(missing)
    (await _scope(session, member, path.agent_id)).require_manage()
    await session.delete(path)
    await session.commit()


async def send_otp(
    session: AsyncSession, member: CurrentMember, run_id: str, code: str
) -> schema.RunDetail:
    scope, run = await _run(session, member, run_id, lock=True)
    scope.require_manage()
    if run.status != "waiting_otp":
        raise ConflictException("Putaran ini tidak sedang menunggu kode.")
    if run.otp_encrypted:
        raise ConflictException("Kode sudah dikirim. Tunggu sebentar.")
    run.otp_encrypted = encryption.encrypt(code, records.otp_context(run.id))
    await records.add_event(session, run, "Kode OTP diterima.", "done")
    await session.commit()
    return await _run_detail(session, scope, run)


async def stop(session: AsyncSession, member: CurrentMember, run_id: str) -> schema.RunDetail:
    scope, run = await _run(session, member, run_id, lock=True)
    scope.require_manage()
    if run.status not in ACTIVE_RUN_STATUSES:
        raise ConflictException("Putaran sudah selesai.")
    message = "Dihentikan pengguna."
    if run.submitted_at:
        message = f"{message} Tombol sudah sempat ditekan; periksa aplikasinya."
    await records.add_event(session, run, message, "blocked")
    run.status, run.message, run.pending, run.otp_encrypted = "stopped", message, None, None
    run.finished_at = utcnow()
    task = await session.get(Task, run.task_id)
    await app_work.sync(session, task, run)
    await session.commit()
    # Role dengan relasi untuk hasil gagal masih dikerjakan sesudah kerjanya dihentikan
    if task.status in ("queued", "running"):
        await enqueue_task(task.id)
    return await _run_detail(session, scope, run)


async def run_file(
    session: AsyncSession, member: CurrentMember, run_id: str, file_id: str
) -> tuple[Path, str, str]:
    """(alamat berkas, nama unduhan, jenis)."""
    scope, run = await _run(session, member, run_id)
    scope.require_manage()
    missing = "Berkas tidak ditemukan."
    found = await session.scalar(
        select(AppFile).where(AppFile.id == parse_id(file_id, missing), AppFile.run_id == run.id)
    )
    path = storage.path_of(found.path) if found else None
    if path is None or not path.is_file():
        raise NotFoundException(missing)
    return path, found.name, found.mime_type


async def evidence_file(
    session: AsyncSession, member: CurrentMember, run_id: str, number: int
) -> Path:
    scope, run = await _run(session, member, run_id)
    scope.require_manage()
    found = await session.scalar(
        select(BrowserRunEvent.id).where(
            BrowserRunEvent.run_id == run.id,
            BrowserRunEvent.no == number,
            BrowserRunEvent.has_screenshot.is_(True),
        )
    )
    path = storage.path_of(evidence.relative(run.organization_id, run.agent_id, run.id, number))
    if found is None or not path.is_file():
        raise NotFoundException("Tangkapan layar tidak ditemukan.")
    return path
