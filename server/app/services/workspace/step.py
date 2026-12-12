"""
Langkah kerja di ruang kerja kode (PLANNING 0.18): role menulis dan menjalankan kode di foldernya
sendiri, berkas di `hasil/` menjadi lampiran tugas, dan ringkasannya menjadi hasil langkah.
"""

import asyncio
import hashlib
import logging
import mimetypes
import shutil
import uuid
from collections.abc import Callable
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.core.config import settings
from app.models import Agent, AgentSkill, Task, TaskAttachment, TaskStep
from app.models.base import utcnow
from app.models.tugas.task import OPEN_STATUSES
from app.services.browser.runner import Job, OverBudget, Usage, _asker
from app.services.browser.session import Stop
from app.services.engine import compose, flow
from app.services.engine.dispatch import enqueue_task
from app.services.engine.execution import fail_step_in, store_result_in
from app.services.engine.runner import RunResult
from app.services.knowledge import storage
from app.services.llm.generation import LlmProvider, ModelFailed, ModelUnavailable
from app.services.llm.local import LocalLlm
from app.services.llm.openrouter import OpenRouterLlm
from app.services.workspace import facts, folder, loop, skills

logger = logging.getLogger("mbuti.workspace")

Sessions = async_sessionmaker[AsyncSession]
TOOL_KEY = "workspace.code"
# Berkas hasil yang disimpan ke tugas: jumlah dan ukuran dibatasi
MAX_FILES = 12
MAX_FILE_BYTES = 200 * 1024 * 1024
MODEL_ROUNDS = 6
MODEL_WAIT_SECONDS = 30
INPUT_TYPES = ("audio/", "image/", "text/", "application/pdf")


async def applies(session: AsyncSession, step: TaskStep, agent: Agent) -> bool:
    """Langkah kerja role yang punya keterampilan ruang kerja dikerjakan di ruang kerjanya."""
    if step.kind != "work" or agent.active_revision_id is None:
        return False
    skills = await session.scalars(
        select(AgentSkill.tools).where(AgentSkill.revision_id == agent.active_revision_id)
    )
    return any(
        isinstance(tool, dict) and tool.get("key") == TOOL_KEY
        for tools in skills
        for tool in tools or []
    )


async def enqueue(task_id: uuid.UUID, step_id: uuid.UUID) -> None:
    """Bila antrean tidak tersedia, langkah yang diam akan dikirim ulang penjadwal."""
    from app.workers.browser import execute_workspace

    try:
        await asyncio.to_thread(
            execute_workspace.apply_async,
            args=[str(task_id), str(step_id)],
            retry_policy={"max_retries": 1, "interval_start": 0.2},
        )
    except Exception as exc:
        logger.error("Antrean ruang kerja tidak tersedia: %s", type(exc).__name__)


def _clear(path: Path) -> None:
    for child in path.iterdir():
        shutil.rmtree(child) if child.is_dir() else child.unlink()


async def _stage(session: AsyncSession, task: Task, root: Path) -> list[str]:
    """Kosongkan masukan dan hasil tugas lalu; salin lampiran tugas ke `masukan/`."""
    for name in (folder.INPUT_DIR, folder.OUTPUT_DIR):
        await asyncio.to_thread(_clear, root / name)
    await asyncio.to_thread(skills.stage, root)
    rows = await session.scalars(
        select(TaskAttachment)
        .where(
            TaskAttachment.task_id == task.id,
            TaskAttachment.organization_id == task.organization_id,
            TaskAttachment.source != "hasil",
        )
        .order_by(TaskAttachment.created_at)
    )
    names: list[str] = []
    for attachment in rows:
        source = storage.path_of(attachment.storage_path)
        if not source.is_file():
            continue
        name = Path(attachment.file_name).name
        if name in names:
            name = f"{len(names) + 1}-{name}"
        await asyncio.to_thread(shutil.copyfile, source, root / folder.INPUT_DIR / name)
        names.append(name)
    return names


def _instruction(
    task: Task, materials: list[tuple[str, str]], inputs: list[str], guidance: str = ""
) -> str:
    parts = ["\n".join(p for p in (task.title, task.brief) if p)]
    if guidance:
        parts.append(f"Instruksi role dari pemilik (ikuti saat bekerja):\n{guidance}")
    required = [
        (label, text) for label, text in materials if not label.startswith("Masukan konsultasi")
    ]
    consults = [
        (label, text) for label, text in materials if label.startswith("Masukan konsultasi")
    ]
    if required:
        parts.append(
            "ACUAN WAJIB DARI TIM & PEMERIKSA (ikuti semua bagian ini secara lengkap dan akurat "
            "saat membangun hasil):"
        )
        parts += [f"{label}:\n{text}" for label, text in required]
    if consults:
        parts.append(
            "Catatan konsultasi (hanya konteks, BUKAN syarat tugas; abaikan bagian yang berkata "
            "informasi tidak ditemukan):"
        )
        parts += [f"{label}:\n{text}" for label, text in consults]
    if inputs:
        listed = ", ".join(f"{folder.INPUT_DIR}/{name}" for name in inputs)
        parts.append(f"Berkas masukan dari pemberi tugas: {listed}")
    return "\n\n".join(parts)


async def _save(
    session: AsyncSession, task: Task, step: TaskStep, root: Path, files: list[Path]
) -> tuple[list[str], list[str]]:
    """Berkas hasil menjadi lampiran tugas (beserta pratinjau/contact sheet untuk pemeriksa)."""
    saved: list[str] = []
    descriptions: list[str] = []
    for path in files[:MAX_FILES]:
        if path.stat().st_size > MAX_FILE_BYTES or path.stat().st_size == 0:
            continue
        data = await asyncio.to_thread(path.read_bytes)
        extension = path.suffix.lstrip(".").lower() or "bin"
        stored = await asyncio.to_thread(storage.save, task.organization_id, extension, data)
        page_paths: list[str] = []
        if extension in ("mp4", "mov"):
            sheets = await asyncio.to_thread(facts.contact_sheets, root, path)
            for sheet in sheets:
                page_paths.append(
                    await asyncio.to_thread(storage.save, task.organization_id, "webp", sheet)
                )
        elif extension in ("png", "jpg", "jpeg", "webp"):
            webp = await asyncio.to_thread(facts.image_webp, path)
            if webp:
                page_paths.append(
                    await asyncio.to_thread(storage.save, task.organization_id, "webp", webp)
                )
        session.add(
            TaskAttachment(
                organization_id=task.organization_id,
                task_id=task.id,
                source="hasil",
                file_name=path.name[:200],
                storage_path=stored,
                mime_type=mimetypes.guess_type(path.name)[0] or "application/octet-stream",
                size_bytes=len(data),
                sha256=hashlib.sha256(data).hexdigest(),
                page_paths=page_paths,
            )
        )
        saved.append(path.name)
        descriptions.append(await asyncio.to_thread(facts.describe, path))
    return saved, descriptions


async def _fail(sessions: Sessions, task_id, step_id, reason: str, code: str) -> None:
    async with sessions() as session:
        task = await flow.lock_task(session, task_id)
        step = await session.get(TaskStep, step_id)
        if task.status in OPEN_STATUSES and step.status == "running":
            await fail_step_in(session, task, step, reason, code)
        await session.commit()
    await enqueue_task(task_id)


def provider_kind() -> str:
    """Penyedia model ruang kerja: local (server sendiri), openrouter, atau gemini."""
    provider = settings.WORKSPACE_PROVIDER
    if provider in ("local", "openrouter", "gemini"):
        return provider
    return "openrouter" if settings.OPENROUTER_API.get_secret_value() else "gemini"


def uses_openrouter() -> bool:
    return provider_kind() == "openrouter"


def _outside_asker(sessions: Sessions, job: Job, usage: Usage, llm, text_models, vision_models):
    """Model di luar Gemini, dicoba berurutan; tanpa biaya per panggilan, pemakaian dicatat."""

    async def ask(system: str, user: str, schema: dict, strong: bool = False, images=None) -> dict:
        reason = "tidak ada model yang dikonfigurasi."
        for model in vision_models if images else text_models:
            try:
                generation = await llm.generate(model, system, user, schema, images or ())
            except (ModelUnavailable, ModelFailed) as exc:
                reason = str(exc)
                continue
            usage.model = model
            usage.tokens += generation.input_tokens + generation.output_tokens
            async with sessions() as session:
                task = await flow.lock_task(session, job.task_id)
                task.updated_at = utcnow()
                await session.commit()
            return generation.data
        raise Stop(f"Model tidak tersedia: {reason}")

    return ask


def local_ready() -> bool:
    """Server model sendiri sudah diatur (token terisi) sehingga bisa dipakai sebagai cadangan."""
    return bool(settings.LOCAL_LLM_API_KEY.get_secret_value()) or "127.0.0.1" in (
        settings.LOCAL_LLM_BASE_URL
    )


def _local(sessions: Sessions, job: Job, usage: Usage):
    # Server sendiri: nama model dari LOCAL_LLM_MODEL; gambar hanya bila model membacanya
    model = [settings.LOCAL_LLM_MODEL]
    vision = model if settings.LOCAL_LLM_VISION else []
    return _outside_asker(sessions, job, usage, LocalLlm(), model, vision)


def _outside(sessions: Sessions, job: Job, usage: Usage):
    if provider_kind() == "local":
        return _local(sessions, job, usage)
    return _outside_asker(
        sessions,
        job,
        usage,
        OpenRouterLlm(),
        settings.WORKSPACE_OPENROUTER_MODELS,
        settings.WORKSPACE_OPENROUTER_VISION_MODELS,
    )


async def execute(
    sessions: Sessions,
    task_id: uuid.UUID,
    step_id: uuid.UUID,
    llm_provider: Callable[[], LlmProvider],
    *,
    drive: Callable | None = None,
) -> None:
    """Satu langkah kerja: siapkan folder, jalankan putaran, simpan hasil, lanjutkan tugas."""
    from app.services.engine import audio
    from app.services.engine.execution import _attachment_ids, _materials

    async with sessions() as session:
        task = await session.get(Task, task_id)
        step = await session.get(TaskStep, step_id)
        if task is None or step is None:
            return
        if task.status not in OPEN_STATUSES or step.status != "running":
            return
        agent = await session.get(Agent, step.agent_id)
        root = folder.root_of(task.organization_id, agent.id)
        inputs = await _stage(session, task, root)
        # Model gratis boleh menyimpan prompt: masukan konsultasi (dari dokumen organisasi) tidak
        # ikut dikirim ke sana; judul dan arahan tugas dari pemberi tugas tetap.
        if uses_openrouter():
            materials = []
        else:
            materials = await _materials(session, step)
            ids = await _attachment_ids(session, task, step)
            materials.extend(await audio.transcript_materials(session, task.organization_id, ids))
        # Instruksi role bisa memuat aturan internal: tidak dikirim ke model gratis
        guidance = "" if uses_openrouter() else (agent.instructions or "").strip()[:4000]
        instruction = _instruction(task, materials, inputs, guidance)
        job = Job(
            organization_id=task.organization_id,
            agent_id=agent.id,
            account_id=agent.id,
            user_id=None,
            task_id=task.id,
            step_id=step.id,
            command=instruction,
            material="",
            creds=None,
            state=None,
        )
        await session.commit()

    usage = Usage()
    gemini = _asker(sessions, job, llm_provider(), usage)

    def either(first, second):
        """Dua arah: bila model pertama macet atau menolak, coba yang kedua, dan sebaliknya."""

        async def ask(*args, **kwargs):
            try:
                return await first(*args, **kwargs)
            except Stop as exc:
                if isinstance(exc, OverBudget):
                    raise
                return await second(*args, **kwargs)

        return ask

    if provider_kind() != "gemini":
        # Jatah model gratis kecil atau server sedang mati: lanjut dengan Gemini
        ask = either(_outside(sessions, job, usage), gemini)
    elif local_ready():
        # Gemini sibuk atau jatahnya habis: lanjut dengan server sendiri
        ask = either(gemini, _local(sessions, job, usage))
    else:
        ask = gemini

    async def strong(*args, **kwargs):
        # Tanda hidup: tanpa ini langkah yang berjalan lama dianggap ditinggalkan
        async with sessions() as session:
            current = await session.get(TaskStep, step_id)
            current.claimed_at = utcnow()
            await session.commit()
        # Model sering sibuk: coba model terkuat lalu yang biasa, dan tunggu bergantian sebelum
        # menyerah. Ruang kerja berjalan lama; satu gangguan singkat tidak boleh menggagalkannya.
        for attempt in range(MODEL_ROUNDS):
            for strongest in (True, False) if settings.WORKSPACE_STRONG_FIRST else (False, True):
                try:
                    return await ask(*args, strong=strongest, **kwargs)
                except OverBudget:
                    raise
                except Stop as exc:
                    last = exc
            await asyncio.sleep(MODEL_WAIT_SECONDS * (attempt + 1))
        raise last

    try:
        result = await (drive or loop.work)(root, instruction, strong)
    except Stop as exc:
        status = "over_budget" if isinstance(exc, OverBudget) else "workspace_error"
        await _fail(sessions, task_id, step_id, exc.message, status)
        return
    except Exception as exc:
        logger.error("Ruang kerja %s gagal: %s", step_id, type(exc).__name__)
        await _fail(
            sessions, task_id, step_id, "ruang kerja berhenti tak terduga.", "internal_error"
        )
        return
    if not result.ok:
        await _fail(
            sessions, task_id, step_id, result.answer or "tidak selesai.", "workspace_failed"
        )
        return

    async with sessions() as session:
        task = await flow.lock_task(session, task_id)
        step = await session.get(TaskStep, step_id)
        if task.status not in OPEN_STATUSES or step.status != "running":
            await session.commit()
            return
        agent = await session.get(Agent, step.agent_id)
        names, descriptions = await _save(session, task, step, root, result.files)
        output = result.answer
        if descriptions:
            output += "\n\nBerkas hasil:\n" + "\n".join(f"- {d}" for d in descriptions)
        flow.log(
            session, task, "workspace_done", f"Ruang kerja selesai: {len(names)} berkas.", step.id
        )
        await store_result_in(
            session,
            task,
            step,
            RunResult(
                status="done",
                output=output,
                notes="",
                prompt_preview="",
                model=usage.model,
                tokens=usage.tokens,
                compose_mode=compose.effective(
                    task.compose_mode, agent.compose_mode if agent else None
                ),
            ),
        )
        task.updated_at = utcnow()
        await session.commit()
    await enqueue_task(task_id)
