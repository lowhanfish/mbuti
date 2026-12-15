"""
Kerja di aplikasi di dalam tugas (kontrak API bagian 22).

Langkah kerja role pertama tidak memanggil model dari dokumen, melainkan membuat satu putaran
peramban. Hasil putaran itu menjadi hasil langkahnya.
"""

import asyncio
import logging
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, UnprocessableEntityException
from app.models import (
    Agent,
    AppNote,
    Approval,
    BrowserRun,
    Membership,
    Schedule,
    ScheduleRun,
    Task,
    TaskStep,
    VaultAccount,
)
from app.models.base import utcnow
from app.models.browser.run import ACTIVE_RUN_STATUSES
from app.models.tugas.task import OPEN_STATUSES
from app.services.browser import accounts, live, records
from app.services.engine import flow as engine

logger = logging.getLogger("mbuti.app_work")

GONE = "Akun brankas yang dipilih sudah dihapus atau bukan milik role ini."
NOT_WAITING = "Putaran ini sudah tidak menunggu keputusan."
ANNOUNCE = "buka putarannya untuk melihat dan memutuskan."
MAX_NOTES = 40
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


LEARN_COMMAND = (
    "MODE BELAJAR. Jelajahi aplikasi ini untuk memahami cara memakainya, tanpa mengubah atau "
    "mengirim data apa pun (tombol simpan, kirim, hapus tidak ditekan). Sebagai jawaban akhir, "
    "tulis panduan singkat berbahasa Indonesia untuk dirimu sendiri: menu dan halaman penting, "
    "kolom wajib, urutan mengisi, dan tombol yang menyimpan. Hanya yang benar-benar kamu lihat."
)
MAX_GUIDE_NOTES = 5
MAX_LEARNED_NOTES = 5
LEARNED = "Cara (dipelajari sendiri): "


async def save_guide(session: AsyncSession, run: BrowserRun, text: str) -> None:
    """Panduan hasil mode belajar disimpan sebagai catatan aplikasi, dibaca di tugas berikutnya."""
    text = text.strip()
    if run.account_id is None or not text:
        return
    for number, start in enumerate(range(0, len(text), 950)):
        if number >= MAX_GUIDE_NOTES:
            break
        session.add(
            AppNote(
                organization_id=run.organization_id,
                agent_id=run.agent_id,
                account_id=run.account_id,
                kind="how",
                text=f"Panduan {number + 1}:\n{text[start : start + 950]}"[:1000],
            )
        )


async def save_how(session: AsyncSession, run: BrowserRun, how: str) -> None:
    """Jalur yang terbukti benar diingat per akun; yang terlama dibuang agar tidak menumpuk."""
    if run.account_id is None or not how.strip():
        return
    text = f"{LEARNED}{how.strip()}"[:1000]
    notes = list(
        await session.scalars(
            select(AppNote)
            .where(AppNote.account_id == run.account_id, AppNote.text.startswith(LEARNED))
            .order_by(AppNote.updated_at)
        )
    )
    if any(note.text == text for note in notes):
        return
    for note in notes[: max(0, len(notes) - MAX_LEARNED_NOTES + 1)]:
        await session.delete(note)
    session.add(
        AppNote(
            organization_id=run.organization_id,
            agent_id=run.agent_id,
            account_id=run.account_id,
            kind="how",
            text=text,
        )
    )


def new_run(task: Task, step: TaskStep, account: VaultAccount, material: str) -> BrowserRun:
    command = "\n".join(part for part in (task.title, task.brief) if part)
    learn = bool((task.app or {}).get("learn"))
    if learn:
        command = f"{LEARN_COMMAND}\n{command}"
    inputs = {"perintah": command[:MAX_COMMAND], "bahan": material[:MAX_MATERIAL]}
    memory = {"learn": True} if learn else {}
    # Izin sekali dari tugas rutin (PLANNING 0.23): akses dan menyimpan tidak ditanya lagi
    if access_by := task.app.get("access_by"):
        inputs[accounts.ACCESS_OK] = access_by
        memory["change_granted"] = True
    return BrowserRun(
        id=uuid.uuid4(),
        organization_id=task.organization_id,
        agent_id=step.agent_id,
        account_id=account.id,
        task_id=task.id,
        step_id=step.id,
        status="queued",
        inputs=inputs,
        outputs=[],
        memory=memory or None,
        created_by_member_id=task.created_by_member_id,
    )


async def enqueue_run(run_id: object) -> None:
    """Bila antrean tidak tersedia, penjadwal akan mengirim putaran ini kemudian."""
    # Diimpor di sini: worker peramban mengimpor modul ini lewat pelarinya
    from app.workers.browser import execute_browser_run

    try:
        await asyncio.to_thread(
            execute_browser_run.apply_async,
            args=[str(run_id)],
            retry_policy={"max_retries": 1, "interval_start": 0.2},
        )
    except Exception as exc:
        logger.error("Antrean peramban tidak tersedia: %s", type(exc).__name__)


async def pending_approval(
    session: AsyncSession, task_id: uuid.UUID, run_id: uuid.UUID
) -> Approval | None:
    return await session.scalar(
        select(Approval)
        .where(
            Approval.task_id == task_id,
            Approval.status == "pending",
            Approval.follow_up["run_id"].astext == str(run_id),
        )
        .limit(1)
    )


async def decide_run(
    session: AsyncSession,
    task: Task,
    run_id: str,
    decision: str,
    member: Membership,
    comment: str = "",
) -> None:
    """Akibat keputusan manusia atas persetujuan kerja di aplikasi. Tugas sudah dikunci."""
    run = await records.lock_run(session, uuid.UUID(run_id))
    # Pertanyaan pun boleh ditolak, yang menghentikan tugas
    if run is None or run.status not in ("waiting_approval", "waiting_answer"):
        raise ConflictException(NOT_WAITING)
    await decide(session, task, run, decision, member, comment)


async def _close_approvals(session: AsyncSession, task: Task, run_id: uuid.UUID) -> None:
    for approval in await engine.pending_approvals(session, task):
        if (approval.follow_up or {}).get("run_id") == str(run_id):
            approval.status = "rejected"
            approval.comment = "Putaran dihentikan."
            approval.decided_at = utcnow()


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
    elif run.status in ("waiting_approval", "waiting_answer"):
        pending = run.pending
        question = pending["kind"] in ("question", "button")
        await engine.request_approval(
            session,
            task,
            step_id=step.id,
            reason="app_question" if question else "app",
            question=pending["question"],
            requested_from=await engine.owner_of(session, step.agent_id, task),
            follow_up={
                "type": "browser_run",
                "run_id": str(run.id),
                "values": pending.get("values", []),
                "shot": pending.get("shot"),
                "question_kind": pending["kind"] if question else None,
                "app_kind": pending["kind"],
                "choices": pending.get("choices", []),
            },
            announce=ANNOUNCE,
        )
        task.status = "waiting_approval"
    elif run.status in ("failed", "stopped"):
        await _close_approvals(session, task, run.id)
        await fail_step_in(
            session, task, step, f"kerja di aplikasi tidak selesai: {run.message}", "app_error"
        )
    task.updated_at = utcnow()


async def _usable(session: AsyncSession, task: Task, run: BrowserRun) -> None:
    agent = await session.get(Agent, run.agent_id)
    found = await availability(session, task.organization_id, agent, str(run.account_id))
    if isinstance(found, str):
        raise ConflictException(found)


def _resume(task: Task, run: BrowserRun, memory: dict) -> None:
    run.memory = memory
    run.status, run.message, run.pending, run.claimed_at = "queued", "", None, None
    task.status = "running"
    task.updated_at = utcnow()


def _with_extra(memory: dict, extra: str) -> dict:
    """Tambahan dari pemilik pada persetujuan ("ya, tapi ...") sampai ke role."""
    if not extra:
        return memory
    history = [
        *memory.get("history", []),
        f'- {live.OWNER_EXTRA} "{extra}". Ikuti tambahan itu.',
    ]
    return {**memory, "history": history}


async def decide(
    session: AsyncSession,
    task: Task,
    run: BrowserRun,
    decision: str,
    member: Membership,
    comment: str = "",
) -> None:
    """Keputusan atas tombol yang akan ditekan. Tugas dan putaran sudah dikunci."""
    name = await engine.member_name(session, member.id)
    access = (run.pending or {}).get("kind") == "access"
    extra = (comment or "").strip()[:1000]
    if decision != "approved":
        message = "Akses ke akun brankas ditolak." if access else "Ditolak. Tombol tidak ditekan."
        if extra:
            message = f"{message} Alasan: {extra}"
        await records.add_event(session, run, f"{message} ({name})", "blocked")
        records.close(run, "stopped", message)
        await engine.halt(session, task, "failed", "Tugas ditolak dan dihentikan.")
        return
    if run.status != "waiting_approval":
        raise ConflictException(NOT_WAITING)
    await _usable(session, task, run)
    pending = run.pending
    if access:
        # Satu izin untuk seluruh putaran; tombol yang mengubah data tetap mengikuti brankas
        accounts.allow_access(run, member.id)
        await _keep_access(session, task, run, member)
        await records.add_event(session, run, f"Akses diizinkan {name}.", "done")
        granted = not (run.inputs or {}).get(accounts.READ_ONLY)
        _resume(task, run, {**_with_extra(run.memory or {}, extra), "change_granted": granted})
        return
    approved = {k: pending[k] for k in ("key", "values", "target")}
    approved["form"] = pending.get("form")
    await records.add_event(session, run, f"Disetujui {name}.", "done")
    run.approved_by_member_id = member.id
    _resume(
        task,
        run,
        {**_with_extra(run.memory, extra), "approved": approved, "change_granted": True},
    )


async def _keep_access(
    session: AsyncSession, task: Task, run: BrowserRun, member: Membership
) -> None:
    """Izin penanggung jawab atas putaran tugas rutin berlaku juga untuk putaran berikutnya."""
    schedule = await session.scalar(
        select(Schedule)
        .join(ScheduleRun, ScheduleRun.schedule_id == Schedule.id)
        .where(ScheduleRun.task_id == task.id)
    )
    agent = await session.get(Agent, run.agent_id)
    if (
        schedule is None
        or schedule.app is None
        or schedule.app["account_id"] != str(run.account_id)
        or (schedule.title, schedule.brief) != (task.title, task.brief)
        or agent.owner_member_id != member.id
    ):
        return
    schedule.app = {**schedule.app, "access_by": str(member.id)}


async def _save_note(
    session: AsyncSession,
    run: BrowserRun,
    member: Membership,
    kind: str,
    text: str,
    *,
    button_key: str | None = None,
    verdict: str | None = None,
) -> None:
    """Catatan tombol yang sama atau pertanyaan yang sama diperbarui, bukan ditambah."""
    if run.account_id is None:
        return
    notes = list(
        await session.scalars(
            select(AppNote)
            .where(AppNote.account_id == run.account_id, AppNote.kind == kind)
            .order_by(AppNote.updated_at)
        )
    )
    first_line = text.split("\n", 1)[0]
    found = next(
        (
            n
            for n in notes
            if (button_key and (n.button_key == button_key or n.text.startswith(first_line)))
            or (not button_key and n.text.split("\n", 1)[0] == first_line)
        ),
        None,
    )
    if found is None:
        if len(notes) >= MAX_NOTES:
            await session.delete(notes[0])
        found = AppNote(
            organization_id=run.organization_id,
            agent_id=run.agent_id,
            account_id=run.account_id,
            kind=kind,
        )
        session.add(found)
    found.text = text[:1000]
    found.button_key, found.verdict = button_key, verdict
    found.answered_by_member_id = member.id
    found.updated_at = utcnow()


async def answer(
    session: AsyncSession,
    task: Task,
    run: BrowserRun,
    approval: Approval | None,
    choice: int | None,
    text: str,
    member: Membership,
) -> None:
    """Jawaban pemilik atas pertanyaan role. Tugas dan putaran sudah dikunci."""
    pending = run.pending
    labels = {item["no"]: item["label"] for item in pending["choices"]}
    if choice is not None and choice not in labels:
        raise UnprocessableEntityException("Pilihan itu tidak ada.")
    if pending["kind"] == "button" and choice is None:
        raise UnprocessableEntityException("Pilih salah satu fungsi tombol.")
    if choice is None and not text and not labels:
        raise UnprocessableEntityException("Tulis arahan Anda.")
    await _usable(session, task, run)
    reply = labels[choice] if choice is not None else (text or "Bukan semuanya.")
    if choice is not None and text:
        reply = f"{reply}. {text}"
    memory = {**run.memory}
    if pending["kind"] == "button":
        verdict = next(v for no, _, v in live.BUTTON_CHOICES if no == choice)
        memory["rules"] = {**memory["rules"], pending["key"]: verdict}
        await _save_note(
            session,
            run,
            member,
            "button",
            f"{pending['button']}:\n{labels[choice]}.",
            button_key=pending["key"],
            verdict=verdict,
        )
    elif pending["topic"] == "how":
        # Jawaban tentang data (mis. pegawai yang mana) tidak disimpan
        await _save_note(session, run, member, "how", f"{pending['question']}\nJawaban: {reply}")
    memory["history"] = [
        *memory["history"],
        f'- Anda bertanya: "{pending["question"]}" {live.ANSWERED} "{reply}"',
    ]
    name = await engine.member_name(session, member.id)
    if approval is not None:
        approval.status, approval.comment = "approved", reply[:1000]
        approval.decided_by_member_id, approval.decided_at = member.id, utcnow()
        # Diimpor di sini: modul WhatsApp ikut memuat mesin ini
        from app.services.wa import permintaan  # noqa: PLC0415

        # Pertanyaan yang dikirim ke WhatsApp tidak bisa dijawab lagi dari sana
        await permintaan.mark_decided(session, approval.id)
    engine.log(session, task, "approval_decided", f"{name} menjawab pertanyaan.", run.step_id)
    await records.add_event(session, run, f"Dijawab {name}.", "done")
    _resume(task, run, memory)


async def hidden_from(
    session: AsyncSession, task: Task, access_role: str, member_id: uuid.UUID
) -> bool:
    """
    Isi akun aplikasi hanya untuk penanggung jawab role pertama (bukan pemantau), pemilik,
    atau admin (kontrak 22.3).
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
        if not await hidden_from(session, task, access_role, member_id):
            continue
        item.last_output = HIDDEN if item.last_output else ""
        # Pertanyaan, jawaban, dan isian bisa memuat isi aplikasi
        if approval.reason in ("app", "app_question"):
            item.question = HIDDEN
            item.comment = "" if approval.reason == "app_question" else item.comment
            if item.app:
                item.app.values, item.app.choices, item.app.screenshot_url = [], [], None
