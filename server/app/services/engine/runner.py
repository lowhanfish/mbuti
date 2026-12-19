"""Satu kali kerja sebuah role: cari dasar di dokumen, minta model, periksa rujukan, catat biaya."""

import asyncio
import logging
import time
import uuid
from dataclasses import dataclass, field, replace

from sqlalchemy import literal, select
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import AppException
from app.models import Agent, LlmCall, Membership, Organization, Unit, User
from app.models.base import utcnow
from app.services import budget
from app.services.engine import compose
from app.services.engine.citations import apply_citations
from app.services.engine.images import (
    ImageInput,
    clean_findings,
    finding_sources,
    page_images,
    save_readings,
)
from app.services.engine.prompts import (
    CONDITION_SCHEMA,
    CONDITION_SYSTEM,
    RoleBrief,
    condition_prompt,
    local_date_and_zone,
    response_schema,
    review_schema,
    system_prompt,
    user_prompt,
)
from app.services.engine.web import number_sources, public_query, searches_today, should_search
from app.services.formation import unggahan, usulan
from app.services.knowledge.scope import visible_to
from app.services.knowledge.search import Hit, rank_chunks, reference_order, to_hit, tokenize
from app.services.letters.content import NO_RULES_LETTER, asks_for_letter, clean_letter
from app.services.letters.report import NO_RULES_REPORT, asks_for_report, clean_report
from app.services.llm.catalog import cost_in_rupiah
from app.services.llm.embedding import EmbeddingProvider
from app.services.llm.generation import (
    Generation,
    LlmProvider,
    ModelFailed,
    ModelUnavailable,
)
from app.services.search import free as free_search
from app.services.sheets.design import (
    NO_RULES_SHEET,
    DataTable,
    asks_for_sheet,
    clean_sheet,
    offers_sheet,
)

logger = logging.getLogger("mbuti.runner")

MAX_EXCERPTS = 6
STATUSES = ("done", "need_info", "not_in_documents")
UNAVAILABLE = "Model AI sedang tidak tersedia. Coba lagi beberapa saat lagi."
NO_EXCERPTS = (
    "Saya tidak menemukan aturan yang relevan di dokumen dalam lingkup saya, jadi saya tidak "
    "akan menyusun hasil yang bisa keliru. Tambahkan dokumen atau perluas lingkup pengetahuan, "
    "lalu coba lagi."
)


@dataclass
class RunResult:
    status: str
    output: str
    notes: str
    prompt_preview: str
    missing_inputs: list[str] = field(default_factory=list)
    citations: list[Hit] = field(default_factory=list)
    # Temuan atas gambar (E1c)
    findings: list[dict] = field(default_factory=list)
    # Sumber internet W1, W2, … (E1d)
    web_sources: list[dict] = field(default_factory=list)
    cost: int = 0
    model: str = ""
    tokens: int = 0
    # Hanya untuk pemeriksaan: approved atau revise
    verdict: str | None = None
    # Isi surat bila hasilnya surat (E3a)
    letter: dict | None = None
    # Rancangan tabel bila hasilnya spreadsheet (E3b)
    sheet: dict | None = None
    # Isi laporan, mode yang dipakai, dan bagian buatan role (E3c)
    report: dict | None = None
    compose_mode: str = compose.DATA
    composed: list[dict] = field(default_factory=list)


@dataclass
class Caller:
    organization_id: uuid.UUID
    user_id: uuid.UUID | None
    # trial, step, atau condition
    kind: str
    task_id: uuid.UUID | None = None
    step_id: uuid.UUID | None = None


RECORD_RETRY_PAUSES = (2, 5, 15)


async def _record(
    session: AsyncSession,
    caller: Caller,
    agent_id: uuid.UUID,
    provider: str,
    model: str,
    tokens: tuple[int, int],
    started: float,
    status: str,
) -> int:
    cost = cost_in_rupiah(model, *tokens)
    # Sesi yang hanya berisi catatan ini boleh diulang bila sambungan database putus sesaat;
    # model sudah dibayar, jadi jawabannya tidak boleh hilang karena pencatatan
    alone = not (session.new or session.dirty or session.deleted)
    call = LlmCall(
        organization_id=caller.organization_id,
        agent_id=agent_id,
        kind=caller.kind,
        task_id=caller.task_id,
        step_id=caller.step_id,
        provider=provider,
        model=model,
        input_tokens=tokens[0],
        output_tokens=tokens[1],
        cost=cost,
        latency_ms=int((time.monotonic() - started) * 1000),
        status=status,
        created_by=caller.user_id,
    )
    for pause in (*RECORD_RETRY_PAUSES, None):
        session.add(call)
        try:
            await session.commit()
            return cost
        except OperationalError:
            if pause is None or not alone:
                raise
            await session.rollback()
            logger.warning("Catatan biaya model gagal disimpan; dicoba lagi dalam %s detik", pause)
            await asyncio.sleep(pause)
    return cost


async def generate_with_fallback(
    session: AsyncSession,
    caller: Caller,
    agent_id: uuid.UUID,
    llm: LlmProvider,
    models: list[str],
    system: str,
    user: str,
    schema: dict,
    images: list[tuple[str, bytes]] | None = None,
    thinking: str | None = None,
) -> tuple[Generation, str, int]:
    """Coba model profil, lalu cadangan bila tidak tersedia. Setiap panggilan dicatat."""
    for model in dict.fromkeys(models):
        started = time.monotonic()
        try:
            # Penyedia lama tanpa dukungan gambar tetap bisa dipakai bila tidak ada gambar
            extra = {"images": images} if images else {}
            if thinking:
                extra["thinking"] = thinking
            generation = await llm.generate(model, system, user, schema, **extra)
        except ModelUnavailable as exc:
            logger.warning("Model %s tidak tersedia: %s", model, exc)
            await _record(session, caller, agent_id, llm.name, model, (0, 0), started, "error")
            continue
        except ModelFailed as exc:
            await _record(
                session,
                caller,
                agent_id,
                llm.name,
                model,
                (exc.input_tokens, exc.output_tokens),
                started,
                "error",
            )
            raise AppException(str(exc), 502) from exc
        cost = await _record(
            session,
            caller,
            agent_id,
            llm.name,
            model,
            (generation.input_tokens, generation.output_tokens),
            started,
            "ok",
        )
        return generation, model, cost
    raise AppException(UNAVAILABLE, 503)


async def _private_names(session: AsyncSession, organization_id: uuid.UUID) -> list[str]:
    """Nama anggota dan role, agar tidak terkirim ke mesin pencari."""
    members = await session.scalars(
        select(User.full_name)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.organization_id == organization_id)
    )
    agents = await session.scalars(
        select(Agent.name).where(Agent.organization_id == organization_id)
    )
    return [*members, *agents]


async def search_web(
    session: AsyncSession,
    caller: Caller,
    agent: Agent,
    llm: LlmProvider,
    query: str,
    topic: str,
) -> tuple[list[dict], int]:
    """
    Pencarian gratis lebih dulu, lalu pencarian Google bawaan Gemini (model profil role, lalu
    cadangan). Dicatat sebagai `web_search`. Bila gagal, role tetap bekerja tanpa internet.
    """
    models = (await budget.read_settings(session, caller.organization_id)).models
    searching = replace(caller, kind="web_search")
    keywords = public_query(
        topic, agent.title, await _private_names(session, caller.organization_id)
    )
    await session.commit()
    if settings.WEB_SEARCH_FREE and keywords:
        started = time.monotonic()
        engine, results = await free_search.search(keywords)
        # Yang dicatat hanya hasil akhir, agar satu pencarian tidak terhitung dua kali
        if results or not settings.WEB_SEARCH_PROVIDER_FALLBACK:
            await _record(
                session,
                searching,
                agent.id,
                "ddgs",
                f"gratis:{engine or '-'}",
                (0, 0),
                started,
                "ok" if results else "error",
            )
            return number_sources(results, utcnow().isoformat()), 0
    if settings.WEB_SEARCH_FREE and not settings.WEB_SEARCH_PROVIDER_FALLBACK:
        return [], 0
    for model in dict.fromkeys([models[agent.model_profile], models["fallback"]]):
        started = time.monotonic()
        try:
            result = await llm.search(model, query[:500])
        except ModelUnavailable:
            await _record(session, searching, agent.id, llm.name, model, (0, 0), started, "error")
            continue
        except (ModelFailed, AttributeError) as exc:
            logger.warning("Pencarian internet gagal: %s", exc)
            await _record(session, searching, agent.id, llm.name, model, (0, 0), started, "error")
            return [], 0
        cost = await _record(
            session,
            searching,
            agent.id,
            llm.name,
            model,
            (result.input_tokens, result.output_tokens),
            started,
            "ok",
        )
        return number_sources(result.sources, utcnow().isoformat()), cost
    return [], 0


async def run_agent(
    session: AsyncSession,
    caller: Caller,
    agent: Agent,
    brief: str,
    inputs: dict[str, str],
    llm: LlmProvider,
    embedder: EmbeddingProvider,
    materials: list[tuple[str, str]] | None = None,
    reviewing: bool = False,
    check_inputs: bool = True,
    attachments: list[ImageInput] | None = None,
    web_mode: str = "role",
    tables: list[DataTable] | None = None,
    mode: str | None = None,
    maker_mode: str = compose.DATA,
) -> RunResult:
    """
    `materials` adalah bahan dari langkah sebelumnya. Pemeriksaan tetap memanggil model walau
    tanpa potongan dokumen, karena hasilnya dinilai juga terhadap kriteria. `mode` adalah mode
    penyusunan; kosong berarti mode role. Pemeriksaan selalu memakai aturan Dari data, kecuali
    pembuatnya (`maker_mode`) boleh menyusun sendiri.
    """
    mode = compose.DATA if reviewing else compose.effective(mode, agent.compose_mode)
    organization = await session.get(Organization, caller.organization_id)
    unit = await session.get(Unit, agent.unit_id) if agent.unit_id else None
    today, timezone = local_date_and_zone(utcnow(), organization.timezone)
    role = RoleBrief(
        today=today,
        timezone=timezone,
        name=agent.name,
        title=agent.title,
        unit_name=unit.name if unit else "organisasi",
        organization_name=organization.name,
        organization_description=organization.description,
        goal=agent.goal,
        instructions=agent.instructions,
        output_format=agent.output_format,
        output_template=agent.output_template,
        acceptance_criteria=agent.acceptance_criteria,
        learned=[
            (skill.name, [step["text"] for step in skill.steps])
            for skill in await usulan.learned(session, agent)
        ],
        uploaded=await unggahan.active(session, agent.id),
    )
    labelled = [
        (spec["label"], inputs[spec["key"]]) for spec in agent.input_spec if inputs.get(spec["key"])
    ]
    missing = [
        spec["label"]
        for spec in agent.input_spec
        if check_inputs
        and mode != compose.FREE
        and spec.get("required")
        and not inputs.get(spec["key"])
    ]
    system = system_prompt(role, reviewing, mode=mode, maker_mode=maker_mode)
    if missing:
        return RunResult(
            status="need_info",
            output=f"Saya belum bisa mulai. Mohon lengkapi: {', '.join(missing)}.",
            notes="Isian wajib belum lengkap, jadi model tidak dipanggil.",
            prompt_preview=f"{system}\n\n{user_prompt(brief, labelled, [])}",
            missing_inputs=missing,
            compose_mode=mode,
        )

    query = " ".join(
        [
            brief,
            agent.title,
            *(value for _, value in labelled),
            *(text[:400] for _, text in materials or []),
        ]
    )[:2000]
    excerpts = reference_order(
        (
            await rank_chunks(
                session,
                caller.organization_id,
                query,
                embedder,
                visible_to(
                    literal(agent.knowledge_scope),
                    literal(agent.id, UUID(as_uuid=True)),
                    literal(agent.unit_id, UUID(as_uuid=True)),
                ),
                settings.RETRIEVAL_MAX_DISTANCE,
            )
        )[:MAX_EXCERPTS]
    )
    # Lampiran lebih dulu, lalu halaman pengetahuan bergambar yang terpilih (kontrak 16.6)
    images = list(attachments or [])
    images += await page_images(excerpts, len(images))
    # Internet hanya bila diizinkan dan dokumen kurang; maks satu pencarian per langkah (16.7)
    web: list[dict] = []
    web_cost = 0
    if not reviewing and should_search(agent.web_search, web_mode, query, excerpts):
        if await searches_today(session, caller.organization_id) < settings.WEB_SEARCH_PER_DAY:
            await budget.require_budget(session, caller.organization_id)
            title = next((text for label, text in materials or [] if label == "Judul tugas"), brief)
            web, web_cost = await search_web(session, caller, agent, llm, query, title)
    title = next((text for label, text in materials or [] if label == "Judul tugas"), "")
    tables = [] if reviewing else list(tables or [])
    sheet_offered = not reviewing and (bool(tables) or offers_sheet(f"{title} {brief}"))
    report_request = not reviewing and asks_for_report(f"{title} {brief}")
    if images or web or sheet_offered or report_request or maker_mode != compose.DATA:
        system = system_prompt(
            role,
            reviewing,
            with_images=bool(images),
            with_web=bool(web),
            with_sheet=sheet_offered,
            mode=mode,
            with_report=report_request,
            maker_mode=maker_mode,
        )
    # Selain Dari data, aturan tetap sudah menyuruh menyusun walau rujukannya tidak ada
    no_rules = mode == compose.DATA and not excerpts
    # Surat tetap disusun tanpa aturan: formatnya dicari kemudian dan ditandai (kontrak 18.1)
    letter_request = not reviewing and asks_for_letter(f"{title} {brief}")
    if letter_request and no_rules:
        system = f"{system}\n\n{NO_RULES_LETTER}"
    # Tabel dirancang dari berkas data atau arahan, tanpa harus ada aturan (kontrak 19.2)
    sheet_request = not reviewing and (bool(tables) or asks_for_sheet(f"{title} {brief}"))
    if sheet_request and no_rules:
        system = f"{system}\n\n{NO_RULES_SHEET}"
    if report_request and no_rules:
        system = f"{system}\n\n{NO_RULES_REPORT}"
    user = user_prompt(
        brief,
        labelled,
        excerpts,
        materials,
        [(image.label, image.title, image.excerpt) for image in images],
        web,
        tables,
    )
    preview = f"{system}\n\n{user}"
    requested = letter_request or sheet_request or report_request
    grounded = bool(excerpts or images or web or tables)
    if mode == compose.DATA and not grounded and not reviewing and not requested:
        return RunResult(
            status="not_in_documents",
            output=NO_EXCERPTS,
            notes="Tidak ada potongan dokumen yang cocok, jadi model tidak dipanggil.",
            prompt_preview=preview,
            compose_mode=mode,
        )

    await budget.require_budget(session, caller.organization_id)
    models = (await budget.read_settings(session, caller.organization_id)).models
    agent_id, profile = agent.id, agent.model_profile
    # Transaksi ditutup agar koneksi database tidak menggantung selama model menulis
    await session.commit()
    generation, model, cost = await generate_with_fallback(
        session,
        caller,
        agent_id,
        llm,
        [models[profile], models["fallback"]],
        system,
        user,
        review_schema(maker_mode)
        if reviewing
        else response_schema(
            sheet_offered,
            mode,
            report_request,
            tuple(
                name
                for name, asked in (
                    ("letter", letter_request),
                    ("sheet", sheet_request),
                    ("report", report_request),
                )
                if asked
            ),
        ),
        [(image.label, image.data) for image in images],
    )

    data = generation.data
    status = data.get("status") if data.get("status") in STATUSES else "done"
    if mode != compose.DATA:
        status = "done"
    if web and status == "not_in_documents":
        # Hasil yang bertumpu pada internet tidak dianggap "tidak ada di dokumen"
        status = "done"
        data["notes"] = (
            f"{data.get('notes') or ''} Dasarnya dari internet, di luar dokumen organisasi.".strip()
        )
    sources = data.get("sources") if isinstance(data.get("sources"), list) else []
    sources = [*sources, *finding_sources(data, len(excerpts))]
    output, cited = apply_citations(str(data.get("output") or ""), sources, excerpts)
    findings = (
        clean_findings(data, images, excerpts, cited, agent.acceptance_criteria) if images else []
    )
    if images:
        await save_readings(session, data, images, excerpts)
        await session.commit()
    notes = str(data.get("notes") or "")
    sheet = clean_sheet(data.get("sheet"), tables) if sheet_offered and status == "done" else None
    if status == "done" and not cited and sheet is None:
        notes = (
            f"{notes} Hasil ini tidak merujuk dokumen mana pun; periksa sebelum dipakai.".strip()
        )
    terms = tokenize(query)
    finished = not reviewing and status == "done"
    letter = clean_letter(data.get("letter")) if finished and not report_request else None
    report = clean_report(data.get("report")) if finished and report_request else None
    composed = compose.clean(data.get("composed"), mode, grounded) if finished else []
    return RunResult(
        letter=letter,
        report=report,
        compose_mode=mode,
        composed=composed,
        sheet=sheet,
        status=status,
        output=output,
        notes=notes,
        prompt_preview=preview,
        citations=[to_hit(chunk, terms) for chunk in cited],
        findings=findings,
        web_sources=web,
        cost=cost + web_cost,
        model=model,
        tokens=generation.input_tokens + generation.output_tokens,
        # Jawaban tanpa keputusan yang jelas dianggap perlu revisi, bukan diterima diam-diam
        verdict=("approved" if data.get("verdict") == "approved" else "revise")
        if reviewing
        else None,
    )


async def evaluate_condition(
    session: AsyncSession,
    caller: Caller,
    agent_id: uuid.UUID,
    condition: str,
    material: str,
    llm: LlmProvider,
) -> tuple[bool, str, int]:
    """Dinilai model profil cepat. Kembalikan (terpenuhi, alasan, biaya)."""
    models = (await budget.read_settings(session, caller.organization_id)).models
    await session.commit()
    generation, _, cost = await generate_with_fallback(
        session,
        caller,
        agent_id,
        llm,
        [models["fast"], models["fallback"]],
        CONDITION_SYSTEM,
        condition_prompt(condition, material),
        CONDITION_SCHEMA,
    )
    return generation.data.get("met") is True, str(generation.data.get("reason") or ""), cost
