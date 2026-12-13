"""Percakapan dengan manajer: menyimpan pesan, mengusulkan tugas, dan menjalankannya."""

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
from app.services.formation import usulan
from app.services.llm.catalog import cost_in_rupiah
from app.services.llm.generation import LlmProvider, get_llm_provider
from app.services.manager import brain, plan
from app.services.organisation import lock_organization

HISTORY = 100
CONTEXT_MESSAGES = 12
CONTEXT_TASKS = 15
# Persetujuan lewat kalimat hanya diterima bila model yakin
MIN_CONFIDENCE = 0.8
KIND = "manager"
VIEWER = "Pemantau tidak dapat memberi tugas. Minta pengelola mengubah hak akses Anda."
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


async def history(session: AsyncSession, member: CurrentMember) -> list[ManagerMessage]:
    """Pesan terakhir anggota ini, lama ke baru."""
    rows = await session.scalars(
        select(ManagerMessage)
        .where(ManagerMessage.member_id == member.membership.id)
        .order_by(ManagerMessage.created_at.desc(), ManagerMessage.id)
        .limit(HISTORY)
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
    # Disimpan dulu: transaksi tidak dibiarkan terbuka selama menunggu model
    await session.commit()

    llm = llm or get_llm_provider()
    models = (await budget.read_settings(session, organization_id)).models
    # Yang paling cerdas dulu, lalu cadangan bila penuh (PLANNING 0.23c)
    order = list(dict.fromkeys([models["thorough"], models["balanced"]]))
    roles = await _roles(session, organization_id)
    prompt = await _prompt(session, organization_id, roles, before, text)
    await session.commit()
    started = time.monotonic()
    answer = await brain.think(llm, order, prompt)
    if answer is None:
        session.add(_message(member, "out", BUSY))
        await session.commit()
        return
    generation, model = answer
    session.add(
        LlmCall(
            organization_id=organization_id,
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
    data = generation.data
    intent = data.get("intent")
    reply = str(data.get("reply") or "").strip()[:4000]
    last = next((m for m in reversed(before) if m.direction == "out"), None)
    pending = last if last and (last.proposal or {}).get("status") == "pending" else None

    if intent in ("approve", "cancel") and pending is not None and _sure(data):
        await session.commit()
        if intent == "cancel":
            await cancel(session, member, str(pending.id))
        else:
            await approve(session, member, str(pending.id))
        return
    if intent == "skill":
        await _skill(session, member, roles, data, number)
    elif intent == "task":
        await _propose(session, member, roles, data, reply)
    else:
        # Persetujuan yang ragu atau tanpa usulan tidak pernah menjalankan apa pun
        if intent in ("approve", "cancel"):
            reply = "Saya belum yakin yang Anda maksud. Pakai tombol pada usulan, atau jelaskan."
        session.add(_message(member, "out", reply or "Maaf, saya belum paham. Bisa diulang?"))
    await session.commit()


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


async def approve(session: AsyncSession, member: CurrentMember, message_id: str) -> None:
    """Buat tugas dari usulan. Baris dikunci agar satu usulan hanya menjadi satu tugas."""
    if member.access_role == "viewer":
        raise ConflictException(VIEWER)
    message = await _pending(session, member, message_id)
    proposal = {"new_roles": [], "steps": [], "flow_id": None, "inputs": []} | message.proposal
    # Diimpor di sini: layanan tugas mengimpor mesin yang ikut memuat modul lain
    from app.api.v1.endpoints.admin.tugas import service as tugas  # noqa: PLC0415
    from app.api.v1.endpoints.admin.tugas.schema import TaskCreate  # noqa: PLC0415

    limits = await budget.read_settings(session, member.organization_id)
    row_id = message.id
    try:
        flow_id = None
        if proposal["new_roles"] or (proposal["steps"] and not proposal["flow_id"]):
            # Role, alur, dan tugas tersimpan bersama; bila tugasnya ditolak, semuanya batal
            await lock_organization(session, member.organization_id)
            agent_id, flow_id = await plan.create(session, member, _plan_of(proposal))
        elif proposal["flow_id"]:
            found = await plan.find(session, member.organization_id, proposal["flow_id"])
            agent_id, flow_id = uuid.UUID(found["steps"][0]["agent_id"]), uuid.UUID(found["id"])
        else:
            agent_id = uuid.UUID(proposal["agent_id"])
        account = await _account(session, agent_id)
        body = TaskCreate(
            title=proposal["title"],
            brief=proposal["brief"],
            entry_agent_id=str(agent_id),
            inputs={i["key"]: i["value"] for i in proposal["inputs"]},
            budget_limit=limits.default_task_budget,
            app_account_id=str(account.id) if account else None,
        )
        # Ikut tersimpan bersama tugasnya
        message.proposal = {**proposal, "status": "done"}
        item = await tugas.create_task(session, member, body, flow_id=flow_id)
    except (AppException, ValidationError) as exc:
        await session.rollback()
        reason = exc.message if isinstance(exc, AppException) else "Isian tugas belum lengkap."
        # Rollback membuat objek kedaluwarsa; dibaca ulang
        await session.refresh(member.membership)
        await session.refresh(member.user)
        message = await session.get(ManagerMessage, row_id)
        message.proposal = {**proposal, "status": "failed", "message": reason[:300]}
        session.add(
            _message(member, "out", f"Tugas belum bisa dibuat: {reason} Buat lewat menu Tugas.")
        )
        await session.commit()
        return
    message = await session.get(ManagerMessage, row_id)
    message.proposal = {**proposal, "status": "done", "task_id": item.id}
    session.add(
        _message(
            member, "out", f"Tugas dibuat untuk {proposal['agent_name']}: {proposal['title']}."
        )
    )
    await session.commit()


async def cancel(session: AsyncSession, member: CurrentMember, message_id: str) -> None:
    message = await _pending(session, member, message_id)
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
    session: AsyncSession, member: CurrentMember, roles: list[Agent], data: dict, reply: str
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
        if len(title) < 5:
            session.add(_message(member, "out", reply or "Apa persisnya yang perlu dikerjakan?"))
            return
        first = found["steps"][0]
        entry = next((r for r in roles if str(r.id) == first["agent_id"]), None)
        if entry is not None:
            await _offer(session, member, entry, data, reply, title, found)
        else:
            await _save_proposal(
                session,
                member,
                reply or f"Saya usulkan alur {found['name']}.",
                _proposal(data, title, first, found),
            )
        return
    wanted = str(data.get("role") or "").strip().lower()
    agent = next((r for r in roles if r.name.lower() == wanted), None)
    if agent is None:
        if not roles:
            text = "Belum ada role aktif. Buat dulu di menu Role, lalu beri tugas lewat saya."
        else:
            listed = ", ".join(f"{r.name} ({r.title})" for r in roles)
            text = reply or f"Belum ada role yang cocok. Role aktif: {listed}."
        session.add(_message(member, "out", text[:4000]))
        return
    if len(title) < 5:
        session.add(_message(member, "out", reply or "Apa persisnya yang perlu dikerjakan?"))
        return
    await _offer(session, member, agent, data, reply, title, None)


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
    await _save_proposal(
        session, member, reply or f"Saya usulkan dikerjakan {agent.name}.", proposal
    )


def _proposal(data: dict, title: str, first: dict, found: dict | None) -> dict:
    return {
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
    if last and (last.proposal or {}).get("status") == "pending":
        p = last.proposal
        lines.append(f"\nUSULAN YANG MENUNGGU: {p['title']} untuk {p['agent_name']}.")
        lines.append(f"Arahan usulan: {p['brief'][:800]}")
        if p.get("steps"):
            lines.append(f"Alur usulan {p['flow_name']}: {plan.describe(p)}")
        for role in p.get("new_roles") or []:
            lines.append(f"Role baru yang diusulkan: {role['name']} | {role['title']}")
    else:
        lines.append("\nTidak ada usulan yang menunggu.")
    lines.append(f"\nPesan pengguna sekarang:\n{text}")
    return "\n".join(lines)
