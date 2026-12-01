"""Menjalankan satu putaran dari antrean: kunci, buka aplikasi, simpan hasil, beri tahu."""

import asyncio
import datetime
import logging
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field

from sqlalchemy import literal, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core import encryption
from app.core.config import settings
from app.core.exceptions import AppException
from app.models import (
    Agent,
    AppFile,
    AppNote,
    BrowserFlow,
    BrowserRun,
    Membership,
    Task,
    TaskStep,
    User,
    VaultAccount,
)
from app.models.base import utcnow
from app.models.tugas.task import OPEN_STATUSES
from app.services import budget, mailer
from app.services.browser import accounts, evidence, files, live, paths, records
from app.services.browser.learn import learn
from app.services.browser.records import (
    OUTDATED,
    add_event,
    close,
    lock_run,
    lock_run_and_task,
    new_run,
    otp_context,
    reset_approval,
)
from app.services.browser.replay import replay
from app.services.browser.session import Cancelled, Outcome, Stop, open_session
from app.services.browser.steps import describe
from app.services.engine import app_flow
from app.services.engine import flow as engine
from app.services.engine.dispatch import enqueue_task
from app.services.engine.execution import store_result_in
from app.services.engine.runner import Caller, RunResult, generate_with_fallback
from app.services.knowledge import storage
from app.services.knowledge.scope import visible_to
from app.services.knowledge.search import Hit, rank_chunks, reference_order, to_hit, tokenize
from app.services.llm.embedding import EmbeddingProvider, get_embedding_provider
from app.services.llm.generation import LlmProvider

logger = logging.getLogger("mbuti.browser")

Sessions = async_sessionmaker[AsyncSession]
OTP_POLL_SECONDS = 2.0
MODEL_RETRIES = 3
MODEL_RETRY_SECONDS = 20
# Putaran tanpa kabar selama ini dianggap ditinggalkan worker
STALE_AFTER = datetime.timedelta(minutes=10)
REQUEUE_AFTER = datetime.timedelta(minutes=5)
UNEXPECTED = "Terjadi kesalahan saat membuka aplikasi. Coba lagi."
ABANDONED = "Putaran terputus sebelum selesai. Jalankan lagi."
MAYBE_SENT = (
    "Putaran terputus sesudah tombol ditekan. Mungkin sudah terkirim: periksa aplikasinya "
    "sebelum menjalankan lagi."
)
LEARNED = "Alur tersusun. Periksa langkahnya lalu setujui."
WORK_DONE = "Selesai dikerjakan di aplikasi."
MANUAL_PARTS = 6
MANUAL_LIMIT = 1200
OVER_BUDGET = "Biaya mencapai batas tugas. Tugas dihentikan otomatis."


async def notice(session: AsyncSession, run: BrowserRun, message: str) -> mailer.Email | None:
    """Email untuk penanggung jawab role; diantrekan pemanggil sesudah commit."""
    if run.flow_id:
        wanted = (
            select(User.email, User.full_name, BrowserFlow.name)
            .select_from(BrowserFlow)
            .join(Agent, Agent.id == BrowserFlow.agent_id)
            .where(BrowserFlow.id == run.flow_id)
        )
    else:
        wanted = (
            select(User.email, User.full_name, Task.title.label("name"))
            .select_from(Agent)
            .join(Task, Task.id == run.task_id)
            .where(Agent.id == run.agent_id)
        )
    row = (
        await session.execute(
            wanted.join(Membership, Membership.id == Agent.owner_member_id)
            .join(User, User.id == Membership.user_id)
            .where(Membership.status == "active")
        )
    ).first()
    if row is None:
        return None
    return mailer.browser_notice(row.email, row.full_name, row.name, message, str(run.id))


class DbHooks:
    """Setiap tindakan memakai transaksi pendek dan memeriksa apakah putaran dihentikan."""

    def __init__(self, sessions: Sessions, run_id: uuid.UUID):
        self.sessions = sessions
        self.run_id = run_id

    async def _alive(self, session: AsyncSession) -> BrowserRun:
        run = await lock_run(session, self.run_id)
        if run is None or run.status not in ("running", "waiting_otp"):
            raise Cancelled
        run.claimed_at = utcnow()
        return run

    async def event(
        self, message: str, status: str = "done", step_no: int | None = None, shot=None
    ) -> int:
        async with self.sessions() as session:
            run = await self._alive(session)
            number = await add_event(session, run, message, status, step_no, shot)
            await session.commit()
        return number

    async def checkpoint(self) -> None:
        async with self.sessions() as session:
            await self._alive(session)
            await session.commit()

    async def before_risk(self) -> None:
        async with self.sessions() as session:
            run = await self._alive(session)
            run.submitted_at = utcnow()
            await session.commit()

    async def remember(self, memory: dict) -> None:
        async with self.sessions() as session:
            run = await self._alive(session)
            run.memory = dict(memory)
            await session.commit()

    async def keep_file(self, name: str, extension: str, source: str, data: bytes) -> str:
        async with self.sessions() as session:
            run = await self._alive(session)
            found = AppFile(
                id=uuid.uuid4(),
                organization_id=run.organization_id,
                task_id=run.task_id,
                run_id=run.id,
                name=name[:200],
                mime_type=files.MIME[extension],
                size_bytes=len(data),
                source=source,
            )
            folder = evidence.folder(run.organization_id, records.evidence_owner(run))
            found.path = f"{folder}/{run.id}/berkas/{found.id}{extension}"
            path = storage.path_of(found.path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
            session.add(found)
            await session.commit()
        return str(found.id)

    async def check_file(self, file_id: str, check: str, detail: str) -> None:
        async with self.sessions() as session:
            await self._alive(session)
            found = await session.get(AppFile, uuid.UUID(file_id))
            if found is not None:
                found.check_status, found.check_detail = check, detail[:500]
            await session.commit()

    async def wait_otp(self, question: str, shot) -> str | None:
        wait = datetime.timedelta(seconds=settings.BROWSER_OTP_WAIT_SECONDS)
        until = utcnow() + wait
        async with self.sessions() as session:
            task, _ = await lock_run_and_task(session, self.run_id)
            run = await self._alive(session)
            number = await add_event(
                session, run, "Menunggu kode OTP dari pemilik.", "waiting", None, shot
            )
            run.status = "waiting_otp"
            run.otp_encrypted = None
            run.pending = {
                "kind": "otp",
                "question": question,
                "values": [],
                "shot": number,
                "expires_at": until.isoformat(),
            }
            await app_flow.sync(session, task, run)
            email = await notice(session, run, question)
            await session.commit()
        if email:
            mailer.queue(email)
        while utcnow() < until:
            await asyncio.sleep(OTP_POLL_SECONDS)
            async with self.sessions() as session:
                run = await self._alive(session)
                if run.otp_encrypted:
                    code = encryption.decrypt(run.otp_encrypted, otp_context(run.id))
                    run.otp_encrypted = None
                    run.pending = None
                    run.status = "running"
                    await session.commit()
                    return code
                await session.commit()
        async with self.sessions() as session:
            run = await self._alive(session)
            run.pending = None
            run.status = "running"
            await session.commit()
        return None


@dataclass
class Job:
    organization_id: uuid.UUID
    agent_id: uuid.UUID
    # Kosong untuk kerja langsung
    flow_id: uuid.UUID | None
    account_id: uuid.UUID
    user_id: uuid.UUID | None
    mode: str
    goal: str
    inputs: list[dict]
    steps: list[dict]
    given: dict[str, str]
    approved_step: int | None
    trusted: bool
    creds: object
    state: dict | None
    # Hanya kerja langsung
    task_id: uuid.UUID | None = None
    step_id: uuid.UUID | None = None
    memory: dict | None = None
    notes: list[str] = field(default_factory=list)
    # {sidik tombol: fungsi} dari catatan aplikasi
    rules: dict[str, str] = field(default_factory=dict)


async def _claim(sessions: Sessions, run_id: uuid.UUID) -> Job | None:
    """Ambil putaran yang antre. Yang tidak bisa dijalankan langsung ditutup."""
    email = None
    async with sessions() as session:
        task, run = await lock_run_and_task(session, run_id)
        if run is None or run.status != "queued":
            return None
        run.status = "running"
        run.pending = None
        run.claimed_at = utcnow()
        run.started_at = run.started_at or utcnow()
        flow = await _flow_of(session, run)
        agent = await session.get(Agent, flow.agent_id if flow else run.agent_id)
        account_id = flow.account_id if flow else run.account_id
        account = await session.get(VaultAccount, account_id) if account_id else None
        responsible = (
            await session.get(Membership, agent.owner_member_id) if agent.owner_member_id else None
        )
        reason = None
        if run.task_id and (task is None or task.status not in OPEN_STATUSES):
            close(run, "stopped", "Tugas sudah berakhir.")
            await session.commit()
            return None
        # Kerja langsung boleh dilanjutkan sesudah mengirim, kecuali terputus saat menekan
        interrupted = (
            (run.memory or {}).get("pressing")
            if run.mode == "live"
            else run.submitted_at is not None
        )
        if interrupted:
            reason = MAYBE_SENT
        elif agent.deleted_at is not None:
            reason = "Role sudah dihapus."
        elif run.mode == "replay" and (
            flow.status != "approved" or flow.version != run.flow_version
        ):
            reason = OUTDATED
        else:
            reason = accounts.problem(account, agent, responsible)
        if reason:
            await add_event(session, run, reason, "failed")
            close(run, "failed", reason)
            _learning_failed(flow, run, reason)
            await app_flow.sync(session, task, run)
            email = await notice(session, run, reason)
            await session.commit()
        else:
            user_id = None
            if run.created_by_member_id:
                member = await session.get(Membership, run.created_by_member_id)
                user_id = member.user_id if member else None
            notes = []
            if run.mode == "live":
                notes = list(
                    await session.scalars(
                        select(AppNote)
                        .where(AppNote.account_id == account.id)
                        .order_by(AppNote.updated_at)
                    )
                )
            memory = run.memory
            if run.mode == "live" and memory is None:
                path = await paths.find(session, run)
                memory = {"path": path.steps} if path else None
            job = Job(
                organization_id=run.organization_id,
                agent_id=agent.id,
                flow_id=run.flow_id,
                account_id=account.id,
                user_id=user_id,
                mode=run.mode,
                goal=flow.goal if flow else run.inputs.get("perintah", ""),
                inputs=flow.inputs if flow else [],
                steps=flow.steps if flow else [],
                given=run.inputs,
                approved_step=run.approved_step,
                trusted=bool(flow) and flow.trusted_submit and not run.force_approval,
                creds=accounts.credentials(account),
                state=accounts.stored_session(account) if run.mode in ("replay", "live") else None,
                task_id=run.task_id,
                step_id=run.step_id,
                memory=memory,
                notes=[note.text for note in notes],
                rules={n.button_key: n.verdict for n in notes if n.button_key},
            )
            await session.commit()
            return job
    if email:
        mailer.queue(email)
    return None


async def _flow_of(session: AsyncSession, run: BrowserRun) -> BrowserFlow | None:
    return await session.get(BrowserFlow, run.flow_id) if run.flow_id else None


def _learning_failed(flow: BrowserFlow | None, run: BrowserRun, message: str) -> None:
    if flow and run.mode != "replay" and flow.status == "learning":
        # Perbaikan yang gagal tetap menunggu diperbaiki; belajar pertama dianggap gagal
        flow.status = "needs_repair" if run.mode == "repair" else "failed"
        flow.note = message[:500]
        flow.updated_at = utcnow()


def _asker(sessions: Sessions, job: Job, llm: LlmProvider):
    async def ask(system: str, user: str, schema: dict) -> dict:
        for attempt in range(MODEL_RETRIES):
            try:
                async with sessions() as session:
                    await budget.require_budget(session, job.organization_id)
                    models = (await budget.read_settings(session, job.organization_id)).models
                    generation, _, _ = await generate_with_fallback(
                        session,
                        Caller(job.organization_id, job.user_id, "browser"),
                        job.agent_id,
                        llm,
                        [models["balanced"], models["fallback"]],
                        system,
                        user,
                        schema,
                    )
                return generation.data
            except AppException as exc:
                if exc.status_code != 503 or attempt == MODEL_RETRIES - 1:
                    raise Stop(exc.message) from None
                await asyncio.sleep(MODEL_RETRY_SECONDS)
        raise Stop("Model AI sedang tidak tersedia.")

    return ask


class OverBudget(Stop):
    """Biaya tugas melewati batas, atau anggaran bulanan habis."""


@dataclass
class Usage:
    """Pemakaian model kerja langsung, untuk dicatat pada langkahnya."""

    model: str = ""
    tokens: int = 0


def _live_asker(sessions: Sessions, job: Job, llm: LlmProvider, usage: Usage):
    """Satu panggilan per tindakan; biayanya langsung masuk tugas dan langkahnya."""

    async def ask(system: str, user: str, schema: dict) -> dict:
        for attempt in range(MODEL_RETRIES):
            try:
                async with sessions() as session:
                    try:
                        await budget.require_budget(session, job.organization_id)
                    except AppException as exc:
                        raise OverBudget(exc.message) from None
                    models = (await budget.read_settings(session, job.organization_id)).models
                    generation, model, cost = await generate_with_fallback(
                        session,
                        Caller(
                            job.organization_id, job.user_id, "browser", job.task_id, job.step_id
                        ),
                        job.agent_id,
                        llm,
                        [models["balanced"], models["fallback"]],
                        system,
                        user,
                        schema,
                    )
                break
            except AppException as exc:
                if exc.status_code != 503 or attempt == MODEL_RETRIES - 1:
                    raise Stop(exc.message) from None
                await asyncio.sleep(MODEL_RETRY_SECONDS)
        tokens = generation.input_tokens + generation.output_tokens
        usage.model, usage.tokens = model, usage.tokens + tokens
        async with sessions() as session:
            task = await engine.lock_task(session, job.task_id)
            step = await session.get(TaskStep, job.step_id)
            task.cost_used += cost
            step.cost += cost
            task.updated_at = utcnow()
            over = task.cost_used > task.budget_limit
            await session.commit()
        if over:
            raise OverBudget(OVER_BUDGET)
        return generation.data

    return ask


async def _manual(
    sessions: Sessions, job: Job, embedder: EmbeddingProvider
) -> tuple[list[str], list[Hit]]:
    """Potongan manual yang relevan dengan perintah, dari dokumen dalam lingkup role."""
    async with sessions() as session:
        agent = await session.get(Agent, job.agent_id)
        chunks = reference_order(
            (
                await rank_chunks(
                    session,
                    job.organization_id,
                    job.goal[:2000],
                    embedder,
                    visible_to(
                        literal(agent.knowledge_scope),
                        literal(agent.id, UUID(as_uuid=True)),
                        literal(agent.unit_id, UUID(as_uuid=True)),
                    ),
                    settings.RETRIEVAL_MAX_DISTANCE,
                )
            )[:MANUAL_PARTS]
        )
        await session.commit()
    terms = tokenize(job.goal)
    parts = [
        f"[{n}] {c.document_title}, halaman {c.page_no}, {c.heading}:\n{c.text[:MANUAL_LIMIT]}"
        for n, c in enumerate(chunks, start=1)
    ]
    return parts, [to_hit(chunk, terms) for chunk in chunks]


@dataclass
class Result:
    outcome: Outcome
    state: dict | None = None
    # True: sesi tersimpan harus dibuang
    forget_session: bool = False
    login_failed: bool = False
    over_budget: bool = False


async def _drive(
    job: Job, hooks: DbHooks, ask, state: dict | None, manual: list[str] | None = None
) -> Result:
    async with open_session(job.creds, hooks, state, captures=job.mode == "live") as browser:
        try:
            if job.mode == "live":
                outcome = await live.work(
                    browser,
                    ask,
                    job.goal,
                    job.given.get("bahan", ""),
                    manual or [],
                    job.notes,
                    job.rules,
                    job.memory,
                )
            elif job.mode == "replay":
                outcome = await replay(
                    browser,
                    job.steps,
                    job.inputs,
                    job.given,
                    approved_step=job.approved_step,
                    trusted=job.trusted,
                    resumed_session=state is not None,
                )
            else:
                previous = (
                    [f"- {describe(step)}" for step in job.steps] if job.mode == "repair" else None
                )
                outcome = await learn(browser, ask, job.goal, job.inputs, previous)
        except Stop as stop:
            await hooks.event(stop.message, "failed", None, await browser.screenshot())
            return Result(
                Outcome(stop.status, stop.message),
                forget_session=stop.login_failed,
                login_failed=stop.login_failed,
                over_budget=isinstance(stop, OverBudget),
            )
        keep = browser.logged_in or (state is not None and not outcome.retry_fresh)
        return Result(outcome, state=await browser.state() if keep else None)


async def execute(
    sessions: Sessions,
    run_id: uuid.UUID,
    llm_provider: Callable[[], LlmProvider],
    embedding_provider: Callable[[], EmbeddingProvider] = get_embedding_provider,
) -> str | None:
    """Kerjakan satu putaran. Mengembalikan ID putaran perbaikan yang perlu diantrekan."""
    job = await _claim(sessions, run_id)
    if job is None:
        return None
    hooks = DbHooks(sessions, run_id)
    usage, citations = Usage(tokens=(job.memory or {}).get("tokens", 0)), []
    try:
        manual = []
        if job.mode == "live":
            manual, citations = await _manual(sessions, job, embedding_provider())
            ask = _live_asker(sessions, job, llm_provider(), usage)
        else:
            ask = None if job.mode == "replay" else _asker(sessions, job, llm_provider())
        result = await _drive(job, hooks, ask, job.state, manual)
        if result.outcome.retry_fresh:
            await hooks.event("Sesi tersimpan tidak berlaku, masuk ulang.", "failed")
            result = await _drive(job, hooks, ask, None)
            result.forget_session = result.state is None
    except Cancelled:
        return None
    except Exception as exc:
        # Pesan dan jejak galat peramban bisa memuat password: hanya jenisnya yang dicatat
        logger.error("Putaran %s gagal: %s", run_id, type(exc).__name__)
        result = Result(Outcome("failed", UNEXPECTED))
    answered = None
    if job.mode == "live":
        answered = _answer(result.outcome, usage, citations)
        if result.outcome.memory is not None:
            result.outcome.memory["tokens"] = usage.tokens
    return await _finish(sessions, run_id, job, result, answered)


def _answer(outcome: Outcome, usage: Usage, citations: list[Hit]) -> RunResult:
    """Hasil langkah: jawaban role, yang dibaca program apa adanya, dan catatan manual."""
    parts = [outcome.message]
    if outcome.outputs:
        parts.append("Dibaca dari aplikasi:")
        parts += [f"{item['label']}:\n{item['value']}" for item in outcome.outputs]
    received = (outcome.memory or {}).get("files") or []
    if received and outcome.status == "succeeded":
        listed = "\n".join(f"- {item['name']}" for item in received)
        warning = " Ada yang tidak cocok dengan permintaan." if outcome.mismatch else ""
        parts.append(f"Berkas terlampir pada tugas:{warning}\n{listed}")
    if outcome.note:
        parts.append(f"Catatan manual:\n{outcome.note}")
    return RunResult(
        status="file_mismatch" if outcome.mismatch else "done",
        output="\n\n".join(parts),
        notes="",
        prompt_preview="",
        citations=citations,
        model=usage.model,
        tokens=usage.tokens,
    )


async def _finish(
    sessions: Sessions,
    run_id: uuid.UUID,
    job: Job,
    result: Result,
    answered: RunResult | None = None,
) -> str | None:
    outcome = result.outcome
    email, follow_up = None, None
    async with sessions() as session:
        task, run = await lock_run_and_task(session, run_id)
        if run is None:
            return None
        flow = await _flow_of(session, run)
        account = await session.get(VaultAccount, job.account_id)
        if account is not None:
            if result.login_failed:
                account.login_blocked_at = utcnow()
            if result.forget_session:
                accounts.keep_session(account, None)
            elif result.state is not None:
                accounts.keep_session(account, result.state)
            if outcome.status == "succeeded":
                account.last_used_at = utcnow()
        # Dihentikan pengguna saat langkah terakhir berjalan: keputusannya tidak ditimpa
        if run.status not in ("running", "waiting_otp"):
            await session.commit()
            return None
        run.outputs = outcome.outputs
        if outcome.memory is not None:
            run.memory = outcome.memory
        if run.mode == "live" and outcome.status in ("waiting_approval", "waiting_answer"):
            run.status = outcome.status
            run.pending = outcome.pending
            run.message = (
                "Menunggu persetujuan."
                if outcome.status == "waiting_approval"
                else "Menunggu jawaban."
            )
            run.claimed_at = None
            email = await notice(session, run, outcome.pending["question"])
        elif run.mode == "live" and outcome.status == "succeeded":
            close(run, "succeeded", WORK_DONE)
            step = await session.get(TaskStep, run.step_id)
            if task is not None and task.status in OPEN_STATUSES and step.status == "running":
                engine.log(
                    session,
                    task,
                    "app_done",
                    f"{WORK_DONE} Bukti ada di halaman putaran.",
                    step.id,
                )
                saved = await paths.save(session, run, outcome.path) if outcome.path else None
                if saved:
                    engine.log(session, task, "app_done", saved, step.id)
                await store_result_in(session, task, step, answered)
        elif run.mode == "live" and result.over_budget:
            close(run, "failed", outcome.message)
            if task is not None and task.status in OPEN_STATUSES:
                await engine.halt(session, task, "stopped_budget", outcome.message, run.step_id)
        elif outcome.status == "waiting_approval":
            run.status = "waiting_approval"
            run.pending = outcome.pending
            run.message = "Menunggu persetujuan."
            run.claimed_at = None
            email = await notice(session, run, outcome.pending["question"])
        elif outcome.status == "succeeded" and run.mode != "replay":
            used = {step["key"] for step in outcome.steps if step["source"] == "input"}
            unused = [i["label"] for i in flow.inputs if i["key"] not in used]
            flow.steps = [
                {**step, "shot": [str(run.id), step["shot"]] if step["shot"] else None}
                for step in outcome.steps
            ]
            flow.status = "review"
            flow.note = (
                f"Isian ini tidak terpakai: {', '.join(unused)}. Periksa sebelum menyetujui."[:500]
                if unused
                else ""
            )
            flow.updated_at = utcnow()
            close(run, "succeeded", LEARNED)
        elif outcome.status == "succeeded":
            flow.successful_runs += 1
            flow.updated_at = utcnow()
            close(run, "succeeded", outcome.message)
        elif outcome.status == "needs_repair":
            close(run, "needs_repair", outcome.message)
            email = await notice(session, run, outcome.message)
            if flow.status == "approved" and flow.version == run.flow_version:
                follow_up = _start_repair(session, flow, outcome.message)
        else:
            close(run, "failed", outcome.message)
            _learning_failed(flow, run, outcome.message)
            email = await notice(session, run, outcome.message)
        await app_flow.sync(session, task, run)
        completed = task is not None and task.status == "completed"
        # Sesudah kerja langsung, role berikutnya dikerjakan worker eksekusi
        resume = task is not None and run.mode == "live" and task.status in ("queued", "running")
        await session.commit()
    if email:
        mailer.queue(email)
    if completed or resume:
        # Juga untuk nomor dan berkas surat sesudah tugasnya selesai
        await enqueue_task(task.id)
    return follow_up


def _start_repair(session: AsyncSession, flow: BrowserFlow, reason: str) -> str:
    """Satu percobaan perbaikan otomatis; hasilnya menunggu diperiksa manusia."""
    flow.version += 1
    reset_approval(flow)
    flow.status = "learning"
    flow.note = reason[:500]
    run = new_run(flow, "repair", {i["key"]: i["sample"] for i in flow.inputs}, None)
    session.add(run)
    return str(run.id)


async def recover(sessions: Sessions) -> list[str]:
    """Tutup putaran yang ditinggalkan worker dan kirim ulang yang pesannya hilang."""
    emails = []
    old = (
        BrowserRun.status.in_(("running", "waiting_otp")),
        BrowserRun.claimed_at < utcnow() - STALE_AFTER,
    )
    async with sessions() as session:
        stale = list(await session.scalars(select(BrowserRun.id).where(*old)))
    for run_id in stale:
        async with sessions() as session:
            task, run = await lock_run_and_task(session, run_id)
            # Bisa sudah selesai atau memberi kabar sementara dikunci
            if run is None or not await session.scalar(
                select(BrowserRun.id).where(BrowserRun.id == run_id, *old)
            ):
                continue
            message = MAYBE_SENT if run.submitted_at else ABANDONED
            await add_event(session, run, message, "failed")
            close(run, "failed", message)
            _learning_failed(await _flow_of(session, run), run, message)
            await app_flow.sync(session, task, run)
            emails.append(await notice(session, run, message))
            await session.commit()
            if run.mode == "live" and task is not None and task.status in ("queued", "running"):
                await enqueue_task(task.id)
    async with sessions() as session:
        waiting = await session.scalars(
            select(BrowserRun.id).where(
                BrowserRun.status == "queued", BrowserRun.created_at < utcnow() - REQUEUE_AFTER
            )
        )
        queued = [str(run_id) for run_id in waiting]
        await session.commit()
    for email in filter(None, emails):
        mailer.queue(email)
    return queued
