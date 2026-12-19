"""Percakapan dengan manajer: menyimpan pesan, mengusulkan tugas, dan menjalankannya."""

import contextlib
import time
import uuid

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.core.exceptions import AppException, ConflictException, NotFoundException
from app.models import Agent, Approval, LlmCall, ManagerMessage, Task, VaultAccount, WaNumber
from app.services import audit, budget
from app.services.engine import compose
from app.services.formation import unggahan, usulan
from app.services.llm.catalog import cost_in_rupiah
from app.services.llm.generation import LlmProvider, get_llm_provider
from app.services.manager import brain, gabung, plan, routine
from app.services.organisation import lock_organization

HISTORY = 100
CONTEXT_MESSAGES = 12
CONTEXT_TASKS = 15
# Cukup dijawab model ringan bila ia yakin; maksud lain diulang model cerdas (PLANNING 0.23c)
LIGHT_INTENTS = ("chat", "question", "result")
# Persetujuan lewat kalimat hanya diterima bila model yakin
MIN_CONFIDENCE = 0.8
KIND = "manager"
VIEWER = "Pemantau tidak dapat memberi tugas. Minta pengelola mengubah hak akses Anda."
CHOOSE = "Pilih salah satu pilihannya, atau tulis yang Anda inginkan."
MAX_OPTIONS = 3
UNCLEAR = "Apa persisnya yang perlu dikerjakan?"
BUSY = "Model AI sedang tidak bisa dipakai. Coba kirim lagi sebentar lagi."
NOT_FOUND = "Usulan tidak ditemukan."
STATUS_LABELS = {
    "queued": "antre",
    "running": "dikerjakan",
    "waiting_approval": "menunggu persetujuan",
    "completed": "selesai",
    "failed": "gagal",
    "cancelled": "dihentikan",
}


async def history(
    session: AsyncSession, member: CurrentMember, limit: int = HISTORY
) -> list[ManagerMessage]:
    """Pesan terakhir anggota ini, lama ke baru."""
    rows = await session.scalars(
        select(ManagerMessage)
        .where(ManagerMessage.member_id == member.membership.id)
        .order_by(ManagerMessage.created_at.desc(), ManagerMessage.id)
        .limit(limit)
    )
    return list(rows)[::-1]


async def send(
    session: AsyncSession,
    member: CurrentMember,
    text: str,
    llm: LlmProvider | None = None,
    number: WaNumber | None = None,
) -> None:
    organization_id = member.organization_id
    await budget.require_budget(session, organization_id)
    before = await history(session, member)
    session.add(_message(member, "in", text))
    previous = next((m for m in reversed(before) if m.direction == "out"), None)
    choice = previous if previous and _is_choice(previous.proposal) else None
    meant = _answered(text, choice, before) if choice else text
    # Disimpan dulu: transaksi tidak dibiarkan terbuka selama menunggu model
    await session.commit()

    llm = llm or get_llm_provider()
    models = (await budget.read_settings(session, organization_id)).models
    roles = await _roles(session, organization_id)
    prompt = await _prompt(session, organization_id, roles, before, meant)
    await session.commit()
    data = await _read_message(session, member, llm, models, prompt)
    if data is None:
        session.add(_message(member, "out", BUSY))
        await session.commit()
        return
    intent = data.get("intent")
    reply = str(data.get("reply") or "").strip()[:4000]
    last = next((m for m in reversed(before) if m.direction == "out"), None)
    pending = last if last and (last.proposal or {}).get("status") == "pending" else None

    # Pilihan yang sudah dijawab tidak bisa dipakai lagi
    if choice is not None:
        choice.proposal = {
            **choice.proposal,
            "status": "cancelled" if intent == "cancel" else "done",
        }
        pending = None
    if intent in ("approve", "cancel") and pending is not None and _sure(data):
        await session.commit()
        if intent == "cancel":
            await cancel(session, member, str(pending.id))
        else:
            await approve(session, member, str(pending.id))
        return
    if intent == "result":
        await _result(session, member, data, number)
    elif intent == "merge":
        await _merge(session, member, roles, data)
    elif intent == "skill":
        await _skill(session, member, roles, data, number)
    elif intent == "task":
        await _propose(session, member, roles, data, reply, meant)
    elif intent == "routine":
        await _change_routine(session, member, data, reply, meant)
    elif intent == "options":
        await _offer_choices(session, member, data, reply)
    else:
        # Persetujuan yang ragu atau tanpa usulan tidak pernah menjalankan apa pun
        if intent in ("approve", "cancel"):
            reply = "Saya belum yakin yang Anda maksud. Pakai tombol pada usulan, atau jelaskan."
        session.add(_message(member, "out", reply or "Maaf, saya belum paham. Bisa diulang?"))
    await session.commit()


async def _read_message(
    session: AsyncSession, member: CurrentMember, llm, models: dict, prompt: str
) -> dict | None:
    """
    Model ringan membaca dulu. Tugas, persetujuan, perubahan, atau keraguan diulang model cerdas;
    bila model cerdas penuh, bacaan ringan dipakai, kecuali persetujuan yang tidak boleh ditebak.
    """
    light = list(dict.fromkeys([models["fast"], models["balanced"]]))
    strong = list(dict.fromkeys([models["thorough"], models["balanced"]]))
    started = time.monotonic()
    first = await brain.think(llm, light, prompt)
    if first is not None:
        _record_call(session, member, llm, first[1], first[0], started)
        data = first[0].data
        if data.get("intent") in LIGHT_INTENTS and _sure(data):
            return data
    started = time.monotonic()
    second = await brain.think(llm, strong, prompt)
    if second is not None:
        _record_call(session, member, llm, second[1], second[0], started)
        return second[0].data
    if first is None:
        return None
    data = first[0].data
    return {**data, "confidence": 0} if data.get("intent") in ("approve", "cancel") else data


def _record_call(session, member: CurrentMember, llm, model: str, generation, started) -> None:
    session.add(
        LlmCall(
            organization_id=member.organization_id,
            kind=KIND,
            provider=llm.name,
            model=model,
            input_tokens=generation.input_tokens,
            output_tokens=generation.output_tokens,
            cost=cost_in_rupiah(model, generation.input_tokens, generation.output_tokens),
            latency_ms=int((time.monotonic() - started) * 1000),
            status="ok",
            created_by=member.user.id,
        )
    )


async def offer_skill(
    session: AsyncSession,
    member: CurrentMember,
    filename: str,
    content: str,
    note: str = "",
    llm: LlmProvider | None = None,
) -> None:
    """
    Berkas skill yang dikirim ke manajer (PLANNING 0.23b): ia memilih role yang paling cocok dan
    mengusulkannya. Skill disimpan sebagai draf, dan baru dipakai sesudah usulannya disetujui.
    """
    if member.access_role == "viewer":
        raise ConflictException(VIEWER)
    # Ditolak di sini bila memuat rahasia, sebelum apa pun dikirim ke model
    data = unggahan.parse(filename, content)
    organization_id = member.organization_id
    await budget.require_budget(session, organization_id)
    said = f"Pasang skill: {filename}" + (f"\n{note}" if note else "")
    session.add(_message(member, "in", said))
    await session.commit()

    llm = llm or get_llm_provider()
    models = (await budget.read_settings(session, organization_id)).models
    order = list(dict.fromkeys([models["thorough"], models["balanced"]]))
    roles = await _roles(session, organization_id)
    lines = ["Role aktif:"]
    lines += [f"- {r.name} | {r.title} | {r.goal[:200]}" for r in roles]
    lines += [
        f"\nKeterangan pengguna: {note or '(tidak ada)'}",
        f"<skill>\nNama: {data['name']}\nUraian: {data['description']}",
        data["body"][:4000].replace("<", "‹"),
        "</skill>",
    ]
    await session.commit()
    started = time.monotonic()
    answer = await brain.think(llm, order, "\n".join(lines), brain.SKILL_SYSTEM, brain.SKILL_SCHEMA)
    if answer is None:
        session.add(_message(member, "out", BUSY))
        await session.commit()
        return
    generation, model = answer
    _record_call(session, member, llm, model, generation, started)
    wanted = str(generation.data.get("role") or "").strip().lower()
    agent = next((r for r in roles if r.name.lower() == wanted), None)
    if agent is None:
        text = (
            f'Belum ada role yang cocok untuk skill "{data["name"]}". Kirim lagi dengan '
            "menyebut nama role di keterangannya, atau minta saya membuat role baru dulu."
        )
        session.add(_message(member, "out", text))
    elif not usulan.can_decide(member.membership, agent):
        text = f"Skill {agent.name} hanya bisa dipasang pemilik, admin, atau penanggung jawabnya."
        session.add(_message(member, "out", text))
    else:
        skill = await unggahan.store(
            session,
            organization_id,
            member.membership.id,
            filename,
            content,
            agent_id=agent.id,
        )
        first = {"agent_id": str(agent.id), "name": agent.name, "title": agent.title}
        proposal = _proposal({"brief": skill.body}, skill.name, first, None)
        proposal |= {
            "kind": "skill",
            "skill_id": str(skill.id),
            "notes": [f'"{f["text"]}" ({f["why"]})' for f in skill.flags],
        }
        reason = str(generation.data.get("reason") or "").strip()[:600]
        reply = f"Saya usulkan skill ini dipasang pada {agent.name}. {reason}".strip()
        await _save_proposal(session, member, reply, proposal)
        audit.add_entry(
            session,
            action="skill.unggah",
            organization_id=organization_id,
            user=member.user,
            target=f"{agent.name}: {skill.name}",
        )
    await session.commit()


async def _draft_skill(session: AsyncSession, member: CurrentMember, proposal: dict):
    return await unggahan.find(
        session,
        member.organization_id,
        uuid.UUID(proposal["agent_id"]),
        uuid.UUID(proposal["skill_id"]),
    )


async def _install_skill(
    session: AsyncSession, member: CurrentMember, message: ManagerMessage
) -> None:
    proposal = message.proposal
    agent = await session.get(Agent, uuid.UUID(proposal["agent_id"]))
    if agent is None or not usulan.can_decide(member.membership, agent):
        raise ConflictException("Anda tidak bisa memasang skill pada role itu.")
    try:
        await unggahan.approve(
            session, await _draft_skill(session, member, proposal), member.membership.id
        )
    except (NotFoundException, ConflictException) as exc:
        message.proposal = {**proposal, "status": "failed", "message": exc.message}
        session.add(_message(member, "out", f"Belum bisa dipasang: {exc.message}"))
    else:
        message.proposal = {**proposal, "status": "done"}
        said = f'Skill "{proposal["title"]}" sudah dipasang pada {agent.name}.'
        session.add(_message(member, "out", said))
        audit.add_entry(
            session,
            action="skill.setujui",
            organization_id=member.organization_id,
            user=member.user,
            target=f"{agent.name}: {proposal['title']}",
        )
    await session.commit()


def _answered(text: str, choice: ManagerMessage, before: list[ManagerMessage]) -> str:
    """
    Pilihan yang dipilih ("2" berarti yang kedua) digabung dengan permintaan asalnya, agar
    arahan tugasnya tidak hanya berisi label pilihan.
    """
    labels = [o["label"] for o in choice.proposal["options"]]
    answer = text.strip().rstrip(".")
    if answer.isdigit() and 1 <= int(answer) <= len(labels):
        answer = labels[int(answer) - 1]
    if answer not in labels:
        return text
    asked = next(
        (m.body for m in reversed(before[: before.index(choice)]) if m.direction == "in"), ""
    )
    return f"{asked}\nPilihan saya: {answer}" if asked else answer


async def _skill(
    session: AsyncSession,
    member: CurrentMember,
    roles: list[Agent],
    data: dict,
    number: WaNumber | None,
) -> None:
    """Cara kerja baru disusun lalu dikirim ke WhatsApp; baru disimpan sesudah disetujui."""
    wanted = str(data.get("role") or "").strip().lower()
    agent = next((r for r in roles if r.name.lower() == wanted), None)
    enqueue = None
    if number is None:
        text = "Cara kerja baru untuk saat ini disusun lewat WhatsApp. Kirim permintaannya di sana."
    elif agent is None:
        text = "Cara kerja itu untuk role yang mana? Sebutkan namanya."
    elif not usulan.can_decide(member.membership, agent):
        text = (
            f"Cara kerja baru untuk {agent.name} hanya bisa diminta pemilik, admin, atau "
            "penanggung jawab role itu."
        )
    else:
        topic = str(data.get("brief") or "")
        proposal = await usulan.start(session, agent, member.membership, topic, number)
        enqueue = proposal.id
        audit.add_entry(
            session,
            action="role.cara_kerja",
            organization_id=member.organization_id,
            user=member.user,
            target=f"{proposal.code} untuk {agent.name} lewat WhatsApp",
        )
        text = (
            f"Baik, {agent.name} menyusun cara kerjanya ({proposal.code}). Nanti saya kirim untuk "
            "Anda periksa; baru disimpan bila Anda setuju."
        )
    session.add(_message(member, "out", text))
    if enqueue:
        await session.commit()
        usulan.enqueue(enqueue)


async def _change_routine(
    session: AsyncSession, member: CurrentMember, data: dict, reply: str, asked: str
) -> None:
    if member.access_role == "viewer":
        session.add(_message(member, "out", VIEWER))
        return
    try:
        found = await routine.build_change(session, member, data, asked)
    except routine.Invalid as exc:
        session.add(_message(member, "out", str(exc)))
        return
    proposal = _proposal(found, found["title"], _first(found), None) | found
    proposal["kind"] = "routine"
    await _save_proposal(session, member, reply or "Ini usulan perubahannya.", proposal)


def _first(found: dict) -> dict:
    return {
        "agent_id": found["agent_id"],
        "name": found["agent_name"],
        "title": found["agent_title"],
    }


async def _offer_choices(
    session: AsyncSession, member: CurrentMember, data: dict, reply: str
) -> None:
    """Di luar cara kerja: tidak ada yang diusulkan sebelum pengguna memilih."""
    options = [
        {
            "label": " ".join(str(o.get("label") or "").split())[:80],
            "description": " ".join(str(o.get("description") or "").split())[:200],
        }
        for o in data.get("options") or []
        if isinstance(o, dict) and str(o.get("label") or "").strip()
    ][:MAX_OPTIONS]
    if len(options) < 2:
        session.add(_message(member, "out", reply or CHOOSE))
        return
    proposal = _proposal({}, "", {"agent_id": "", "name": "", "title": ""}, None)
    proposal |= {"kind": "choice", "options": options}
    await _save_proposal(session, member, reply or CHOOSE, proposal)


async def approve(
    session: AsyncSession, member: CurrentMember, message_id: str, via: str = ""
) -> None:
    """Buat tugas dari usulan. Baris dikunci agar satu usulan hanya menjadi satu tugas."""
    if member.access_role == "viewer":
        raise ConflictException(VIEWER)
    message = await _pending(session, member, message_id)
    if _is_choice(message.proposal):
        raise ConflictException(CHOOSE)
    if message.proposal.get("kind") == "skill":
        await _install_skill(session, member, message)
        return
    if message.proposal.get("kind") == "merge":
        await _apply_merge(session, member, message)
        return
    proposal = {"new_roles": [], "steps": [], "flow_id": None, "inputs": []} | message.proposal
    # Diimpor di sini: layanan tugas mengimpor mesin yang ikut memuat modul lain
    from app.api.v1.endpoints.admin.tugas import service as tugas  # noqa: PLC0415
    from app.api.v1.endpoints.admin.tugas.schema import TaskCreate  # noqa: PLC0415
    from app.api.v1.endpoints.admin.tugas_rutin import service as tugas_rutin  # noqa: PLC0415
    from app.api.v1.endpoints.admin.tugas_rutin.schema import ScheduleRequest  # noqa: PLC0415

    limits = await budget.read_settings(session, member.organization_id)
    row_id = message.id
    repeat = proposal.get("routine")
    try:
        flow_id = schedule_id = item = None
        if repeat and repeat["action"] != "create":
            # Ikut tersimpan bersama perubahan jadwalnya
            message.proposal = {**proposal, "status": "done"}
            said, schedule_id = await routine.apply(session, member, proposal)
            agent_id = None
        elif proposal["new_roles"] or (proposal["steps"] and not proposal["flow_id"]):
            # Role, alur, dan tugas tersimpan bersama; bila tugasnya ditolak, semuanya batal
            await lock_organization(session, member.organization_id)
            agent_id, flow_id = await plan.create(session, member, _plan_of(proposal))
        elif proposal["flow_id"]:
            found = await plan.find(session, member.organization_id, proposal["flow_id"])
            agent_id, flow_id = uuid.UUID(found["steps"][0]["agent_id"]), uuid.UUID(found["id"])
        else:
            agent_id = uuid.UUID(proposal["agent_id"])
        if agent_id is not None:
            account = await _account(session, agent_id)
            fields = {
                "title": proposal["title"],
                "brief": proposal["brief"],
                "entry_agent_id": str(agent_id),
                "inputs": {i["key"]: i["value"] for i in proposal["inputs"]},
                "budget_limit": limits.default_task_budget,
                "app_account_id": str(account.id) if account else None,
            }
            # Ikut tersimpan bersama tugasnya
            message.proposal = {**proposal, "status": "done"}
            if repeat:
                body = ScheduleRequest(**fields, rule=repeat["rule"])
                saved = await tugas_rutin.create_schedule(
                    session, member, body, flow_id=flow_id, access_by=member.membership.id
                )
                schedule_id = saved.id
                said = (
                    f"Tugas rutin dibuat untuk {proposal['agent_name']}: {proposal['title']}. "
                    f"{saved.rule_text}"
                )
            else:
                item = await tugas.create_task(
                    session, member, TaskCreate(**fields), flow_id=flow_id
                )
                said = f"Tugas dibuat untuk {proposal['agent_name']}: {proposal['title']}."
    except (AppException, ValidationError) as exc:
        await session.rollback()
        reason = exc.message if isinstance(exc, AppException) else "Isian tugas belum lengkap."
        menu = "Tugas rutin" if repeat else "Tugas"
        # Rollback membuat objek kedaluwarsa; dibaca ulang
        await session.refresh(member.membership)
        await session.refresh(member.user)
        message = await session.get(ManagerMessage, row_id)
        message.proposal = {**proposal, "status": "failed", "message": reason[:300]}
        session.add(
            _message(member, "out", f"Belum bisa dijalankan: {reason} Coba lewat menu {menu}.")
        )
        await session.commit()
        return
    message = await session.get(ManagerMessage, row_id)
    done = {**proposal, "status": "done", "task_id": item.id if item else None}
    if repeat:
        done["routine"] = {**repeat, "schedule_id": schedule_id}
    message.proposal = done
    session.add(_message(member, "out", said))
    audit.add_entry(
        session,
        action="rutin.ubah" if repeat else "tugas.buat",
        organization_id=member.organization_id,
        user=member.user,
        target=f"{proposal['title'][:120]} lewat {via or 'Manajer'}",
    )
    await session.commit()


async def cancel(session: AsyncSession, member: CurrentMember, message_id: str) -> None:
    message = await _pending(session, member, message_id)
    if message.proposal.get("kind") == "skill":
        with contextlib.suppress(NotFoundException):
            draft = await _draft_skill(session, member, message.proposal)
            # Yang sudah disetujui lewat halaman role tidak ikut terhapus
            if draft.status == "draft":
                await session.delete(draft)
    message.proposal = {**message.proposal, "status": "cancelled"}
    session.add(_message(member, "out", "Baik, dibatalkan. Tidak ada yang dibuat."))
    await session.commit()


async def _pending(session: AsyncSession, member: CurrentMember, message_id: str) -> ManagerMessage:
    try:
        key = uuid.UUID(message_id)
    except ValueError:
        raise NotFoundException(NOT_FOUND) from None
    message = await session.scalar(
        select(ManagerMessage)
        .where(ManagerMessage.id == key, ManagerMessage.member_id == member.membership.id)
        .with_for_update()
    )
    if message is None or message.proposal is None:
        raise NotFoundException(NOT_FOUND)
    if message.proposal["status"] != "pending":
        raise ConflictException("Usulan ini sudah diputuskan.")
    return message


async def _propose(
    session: AsyncSession,
    member: CurrentMember,
    roles: list[Agent],
    data: dict,
    reply: str,
    asked: str,
) -> None:
    """Program memeriksa usulan model: role benar ada dan aktif, dan pengirim berhak."""
    if member.access_role == "viewer":
        session.add(_message(member, "out", VIEWER))
        return
    title = " ".join(str(data.get("title") or "").split())[:150]
    found = None
    name = str(data.get("flow") or "").strip().lower()
    if name:
        saved = await plan.saved(session, member.organization_id)
        found = next((f for f in saved if f["name"].lower() == name), None)
    if found is None and (data.get("plan") or {}).get("steps"):
        try:
            found = await plan.build(session, member, data)
        except plan.Invalid as exc:
            session.add(_message(member, "out", str(exc)))
            return
        if member.access_role not in ("owner", "admin"):
            session.add(_message(member, "out", plan.MANAGER_ONLY))
            return
    if found is not None:
        title, data = _completed(title, data, found["name"], asked)
        if len(title) < 5:
            session.add(_message(member, "out", UNCLEAR))
            return
        first = found["steps"][0]
        entry = next((r for r in roles if str(r.id) == first["agent_id"]), None)
        if entry is not None:
            await _offer(session, member, entry, data, reply, title, found)
        else:
            await _scheduled(
                session,
                member,
                reply or f"Saya usulkan alur {found['name']}.",
                _proposal(data, title, first, found),
                data,
                None,
            )
        return
    wanted = str(data.get("role") or "").strip().lower()
    agent = next((r for r in roles if r.name.lower() == wanted), None)
    if agent is None:
        # Kalimat model tidak diteruskan: ia sering berbunyi seolah usulannya sudah dibuat
        listed = ", ".join(f"{r.name} ({r.title})" for r in roles) or "belum ada"
        text = (
            f"Belum ada yang saya usulkan, karena belum ada role yang cocok. Role aktif: {listed}. "
            "Sebutkan siapa yang mengerjakan, atau minta saya menyusun role baru untuk ini."
        )
        session.add(_message(member, "out", text[:4000]))
        return
    title, data = _completed(title, data, "", asked)
    if len(title) < 5:
        session.add(_message(member, "out", UNCLEAR))
        return
    await _offer(session, member, agent, data, reply, title, None)


def _completed(title: str, data: dict, name: str, asked: str) -> tuple[str, dict]:
    """
    Model kadang hanya memilih alur atau role. Judul dan arahan lalu diambil dari nama alur dan
    kata-kata pengguna, agar usulannya tetap muncul dan bisa diperiksa sebelum disetujui.
    """
    brief = str(data.get("brief") or "").strip() or asked
    if len(title) < 5:
        title = " ".join((name if len(name) >= 5 else asked).split())[:150]
    return title, {**data, "brief": brief}


async def _offer(
    session: AsyncSession,
    member: CurrentMember,
    agent: Agent,
    data: dict,
    reply: str,
    title: str,
    found: dict | None,
) -> None:
    """Usulan untuk role yang sudah ada: isian wajibnya lengkap dulu, baru ditawarkan."""
    account = await _account(session, agent.id)
    filled = _filled(data)
    inputs = [
        {"key": s["key"], "label": s["label"], "value": filled[s["key"]]}
        for s in agent.input_spec
        if s["key"] in filled
    ]
    # Sama dengan syarat pembuatan tugas: kerja di aplikasi dan susun bebas tidak memintanya
    if account is None and agent.compose_mode != compose.FREE:
        missing = [
            s["label"] for s in agent.input_spec if s.get("required") and s["key"] not in filled
        ]
        if missing:
            text = f"Sebelum saya usulkan ke {agent.name}, lengkapi dulu: {', '.join(missing)}."
            session.add(_message(member, "out", text))
            return
    first = {"agent_id": str(agent.id), "name": agent.name, "title": agent.title}
    proposal = _proposal(data, title, first, found)
    proposal |= {"inputs": inputs, "app_name": account.name if account else None}
    await _scheduled(
        session, member, reply or f"Saya usulkan dikerjakan {agent.name}.", proposal, data, account
    )


async def _scheduled(
    session: AsyncSession,
    member: CurrentMember,
    reply: str,
    proposal: dict,
    data: dict,
    account: VaultAccount | None,
) -> None:
    """Permintaan berjadwal menjadi usulan tugas rutin, lengkap dengan putaran berikutnya."""
    sentence = str(data.get("schedule") or "").strip()
    if sentence:
        try:
            repeat = await routine.build_new(session, member, sentence, proposal["agent_id"])
        except routine.Invalid as exc:
            session.add(_message(member, "out", str(exc)))
            return
        if account is not None:
            repeat["permission"] = await routine.permission(
                session, member, proposal["agent_id"], account
            )
        proposal |= {"kind": "routine", "routine": repeat}
    await _save_proposal(session, member, reply, proposal)


def _proposal(data: dict, title: str, first: dict, found: dict | None) -> dict:
    return {
        "kind": "task",
        "routine": None,
        "options": [],
        "status": "pending",
        "agent_id": first["agent_id"] or "",
        "agent_name": first["name"],
        "agent_title": first["title"],
        "title": title,
        "brief": str(data.get("brief") or "").strip()[:4000],
        "app_name": None,
        "inputs": [],
        "flow_id": found.get("id") if found else None,
        "flow_name": found["name"] if found else None,
        "description": found["description"] if found else "",
        "final_approval": found["final_approval"] if found else False,
        "new_roles": found["new_roles"] if found else [],
        "steps": found["steps"] if found else [],
        "task_id": None,
        "message": "",
    }


def _plan_of(proposal: dict) -> dict:
    return {
        "name": proposal["flow_name"],
        "description": proposal["description"],
        "final_approval": proposal["final_approval"],
        "new_roles": proposal["new_roles"],
        "steps": proposal["steps"],
    }


async def _result(
    session: AsyncSession, member: CurrentMember, data: dict, number: WaNumber | None
) -> None:
    """Hasil tugas milik anggota ini: dikirim di WhatsApp, atau ditunjukkan tautannya di web."""
    from app.services.wa import kabar, lihat  # noqa: PLC0415 - menghindari impor melingkar

    title = str(data.get("title") or "").strip()
    task = await lihat.finished_task(session, member.membership.id, title)
    if task is None:
        body = "Belum ada hasil dari tugas Anda" + (f' berjudul "{title}".' if title else ".")
    elif number is None:
        body = f'Hasil "{task.title}" beserta berkasnya ada di sini: {kabar.task_link(task)}'
    else:
        wanted = data.get("format")
        body = await lihat.send_task(
            session,
            number,
            member.membership,
            task,
            wanted if wanted in ("pdf", "docx", "xlsx") else None,
        )
    session.add(_message(member, "out", body))


async def _merge(
    session: AsyncSession, member: CurrentMember, roles: list[Agent], data: dict
) -> None:
    """Usul menggabungkan dua role; diperiksa sekarang, dan sekali lagi saat disetujui."""
    named = {r.name.lower(): r for r in roles}
    source = named.get(str(data.get("role") or "").strip().lower())
    target = named.get(str(data.get("into") or "").strip().lower())
    if source is None or target is None:
        text = "Role mana yang digabung ke role mana? Sebutkan kedua namanya."
        session.add(_message(member, "out", text))
        return
    try:
        moved = await gabung.check(session, member, source, target)
    except ConflictException as exc:
        session.add(_message(member, "out", exc.message))
        return
    first = {"agent_id": str(target.id), "name": target.name, "title": target.title}
    title = f"Gabungkan {source.name} ke {target.name}"
    proposal = _proposal({"brief": "\n".join(moved)}, title, first, None)
    proposal |= {"kind": "merge", "source_id": str(source.id)}
    reply = f"Saya usulkan {source.name} dilebur ke {target.name}. Periksa dulu yang akan pindah."
    await _save_proposal(session, member, reply, proposal)


async def _apply_merge(
    session: AsyncSession, member: CurrentMember, message: ManagerMessage
) -> None:
    proposal, row_id = message.proposal, message.id
    await lock_organization(session, member.organization_id)
    source = await session.get(Agent, uuid.UUID(proposal["source_id"]))
    target = await session.get(Agent, uuid.UUID(proposal["agent_id"]))
    try:
        await gabung.merge(session, member, source, target)
    except ConflictException as exc:
        message.proposal = {**proposal, "status": "failed", "message": exc.message[:300]}
        session.add(_message(member, "out", f"Belum bisa digabung: {exc.message}"))
    else:
        message = await session.get(ManagerMessage, row_id)
        message.proposal = {**proposal, "status": "done"}
        said = f"{source.name} sudah digabung ke {target.name}."
        session.add(_message(member, "out", said))
        audit.add_entry(
            session,
            action="role.gabung",
            organization_id=member.organization_id,
            user=member.user,
            target=f"{source.name} ke {target.name}",
        )
    await session.commit()


async def _save_proposal(
    session: AsyncSession, member: CurrentMember, reply: str, proposal: dict
) -> None:
    # Usulan lama yang belum diputuskan digantikan
    for old in await history(session, member):
        if (old.proposal or {}).get("status") == "pending":
            old.proposal = {**old.proposal, "status": "cancelled"}
    session.add(_message(member, "out", reply, proposal))


def _message(
    member: CurrentMember, direction: str, body: str, proposal: dict | None = None
) -> ManagerMessage:
    return ManagerMessage(
        organization_id=member.organization_id,
        member_id=member.membership.id,
        direction=direction,
        body=body[:4000],
        proposal=proposal,
    )


def _is_choice(proposal: dict | None) -> bool:
    return bool(proposal) and proposal.get("kind") == "choice" and proposal["status"] == "pending"


def _sure(data: dict) -> bool:
    try:
        return float(data.get("confidence") or 0) >= MIN_CONFIDENCE
    except (TypeError, ValueError):
        return False


def _filled(data: dict) -> dict[str, str]:
    """Isian dari model; yang kosong atau bentuknya salah diabaikan."""
    found = {}
    for item in data.get("inputs") or []:
        if isinstance(item, dict) and (value := str(item.get("value") or "").strip()):
            found[str(item.get("key"))] = value[:2000]
    return found


async def _account(session: AsyncSession, agent_id: uuid.UUID) -> VaultAccount | None:
    """Role dengan tepat satu akun aplikasi mengerjakannya di aplikasi itu."""
    owned = list(
        await session.scalars(select(VaultAccount).where(VaultAccount.agent_id == agent_id))
    )
    return owned[0] if len(owned) == 1 else None


async def _roles(session: AsyncSession, organization_id: uuid.UUID) -> list[Agent]:
    return list(
        await session.scalars(
            select(Agent)
            .where(
                Agent.organization_id == organization_id,
                Agent.deleted_at.is_(None),
                Agent.status == "active",
            )
            .order_by(func.lower(Agent.name))
        )
    )


async def _prompt(
    session: AsyncSession,
    organization_id: uuid.UUID,
    roles: list[Agent],
    before: list[ManagerMessage],
    text: str,
) -> str:
    lines = ["Role aktif:"]
    for r in roles:
        lines.append(f"- {r.name} | {r.title} | {r.goal[:200]}")
        if r.instructions:
            lines.append(f"    cara kerja: {' '.join(r.instructions.split())[:400]}")
        lines += [
            f"    isian {s['key']}: {s['label']}{' (wajib)' if s.get('required') else ''}"
            for s in r.input_spec
        ]
    if not roles:
        lines.append("- (belum ada)")
    lines.append("\nALUR TERSIMPAN:")
    lines += [
        f"- {f['name']}: {f['description'][:200]} | {plan.describe(f)}"
        for f in await plan.saved(session, organization_id)
    ] or ["- (belum ada)"]
    lines.append("\nTUGAS RUTIN:")
    lines += await routine.lines(session, organization_id)
    rows = await session.execute(
        select(Task.title, Task.status, Task.created_at, Agent.name)
        .join(Agent, Agent.id == Task.entry_agent_id)
        .where(Task.organization_id == organization_id)
        .order_by(Task.created_at.desc())
        .limit(CONTEXT_TASKS)
    )
    lines.append("\nTugas terbaru:")
    lines += [
        f"- {title} | {name} | {STATUS_LABELS.get(status, status)} | {created:%d-%m-%Y}"
        for title, status, created, name in rows
    ] or ["- (belum ada)"]
    waiting = await session.scalar(
        select(func.count())
        .select_from(Approval)
        .join(Task, Task.id == Approval.task_id)
        .where(Task.organization_id == organization_id, Approval.status == "pending")
    )
    lines.append(f"\nPersetujuan yang menunggu (menu Persetujuan): {waiting}")
    if before:
        lines.append("\nPercakapan terakhir (lama ke baru):")
        lines += [
            f"{'Manajer' if m.direction == 'out' else 'Pengguna'}: {m.body[:500]}"
            for m in before[-CONTEXT_MESSAGES:]
        ]
    last = next((m for m in reversed(before) if m.direction == "out"), None)
    if last and _is_choice(last.proposal):
        lines.append("\nPILIHAN YANG MENUNGGU dijawab:")
        lines += [
            f"{n}. {o['label']}: {o['description']}"
            for n, o in enumerate(last.proposal["options"], start=1)
        ]
    elif last and (last.proposal or {}).get("status") == "pending":
        p = last.proposal
        lines.append(f"\nUSULAN YANG MENUNGGU: {p['title']} untuk {p['agent_name']}.")
        lines.append(f"Arahan usulan: {p['brief'][:800]}")
        if p.get("routine"):
            lines.append(
                f"Usulan tugas rutin ({p['routine']['action']}): {p['routine']['rule_text']}"
            )
        if p.get("steps"):
            lines.append(f"Alur usulan {p['flow_name']}: {plan.describe(p)}")
        for role in p.get("new_roles") or []:
            lines.append(f"Role baru yang diusulkan: {role['name']} | {role['title']}")
    else:
        lines.append("\nTidak ada usulan yang menunggu.")
    lines.append(f"\nPesan pengguna sekarang:\n{text}")
    return "\n".join(lines)
