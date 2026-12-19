"""
Menggabungkan dua role lewat manajer (PLANNING 0.23k): kemampuan role yang dilebur pindah ke role
penerima, sehingga satu slot kembali. Pembuat dan pemeriksa tidak pernah digabung, dan penanggung
jawabnya harus orang yang sama. Riwayat lama tetap atas nama role yang dilebur.
"""

from sqlalchemy import delete, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.core.exceptions import ConflictException
from app.models import (
    Agent,
    AgentRelation,
    AgentRevision,
    AgentSkill,
    AppNote,
    AppPath,
    Document,
    FlowPosition,
    ManagerFlow,
    Schedule,
    Task,
    TaskStep,
    UploadedSkill,
    VaultAccount,
    WaRoleSetting,
)
from app.models.agent.formation import OPEN_REVISION_STATUSES
from app.models.base import utcnow
from app.models.tugas.task import OPEN_STATUSES
from app.services.formation import unggahan
from app.services.formation.versions import open_revision, record_manual_version, skills_of

MAX_INSTRUCTIONS = 8000
MAX_GOAL = 500
REVIEW = "review"
# Makin belakang makin luas
SCOPES = ("own", "unit", "organization")
MANAGER_ONLY = "Menggabungkan role hanya bisa dilakukan pemilik atau admin organisasi."


def _instructions(source: Agent, target: Agent) -> str:
    if not source.instructions.strip():
        return target.instructions
    added = f"Juga mengerjakan bagian {source.title} (dari {source.name}):\n{source.instructions}"
    return f"{target.instructions}\n\n{added}".strip()


async def _flows(session: AsyncSession, source: Agent) -> list[ManagerFlow]:
    flows = await session.scalars(
        select(ManagerFlow).where(
            ManagerFlow.organization_id == source.organization_id,
            ManagerFlow.deleted_at.is_(None),
        )
    )
    return [f for f in flows if any(s["agent_id"] == str(source.id) for s in f.steps)]


async def check(
    session: AsyncSession, member: CurrentMember, source: Agent, target: Agent
) -> list[str]:
    """Menolak yang tidak boleh digabung; mengembalikan apa saja yang akan pindah."""
    if member.access_role not in ("owner", "admin"):
        raise ConflictException(MANAGER_ONLY)
    if source.id == target.id:
        raise ConflictException("Sebutkan dua role yang berbeda.")
    for agent in (source, target):
        if agent.deleted_at is not None or agent.status != "active":
            raise ConflictException(f"Role {agent.name} tidak aktif.")
    if source.owner_member_id != target.owner_member_id:
        raise ConflictException(
            f"Penanggung jawab {source.name} dan {target.name} berbeda, jadi tetap dipisah."
        )
    pair = {str(source.id), str(target.id)}
    separate = ConflictException(
        f"{source.name} dan {target.name} saling memeriksa. Pembuat dan pemeriksa tetap terpisah."
    )
    reviews = await session.scalar(
        select(AgentRelation.id)
        .where(
            AgentRelation.deleted_at.is_(None),
            AgentRelation.relation_type == REVIEW,
            AgentRelation.source_agent_id.in_([source.id, target.id]),
            AgentRelation.target_agent_id.in_([source.id, target.id]),
        )
        .limit(1)
    )
    if reviews:
        raise separate
    for flow in await _flows(session, source):
        at = [i for i, s in enumerate(flow.steps) if s["agent_id"] in pair]
        if len(at) < 2:
            continue
        if any(flow.steps[i]["action"] == REVIEW for i in at):
            raise separate
        if at[1] - at[0] != 1:
            raise ConflictException(
                f'Alur "{flow.name}" memakai keduanya di tahap yang terpisah; ubah alurnya dulu.'
            )
    busy = await session.scalar(
        select(Task.id)
        .join(TaskStep, TaskStep.task_id == Task.id)
        .where(TaskStep.agent_id.in_([source.id, target.id]), Task.status.in_(OPEN_STATUSES))
        .limit(1)
    )
    if busy:
        raise ConflictException(
            "Salah satunya masih mengerjakan tugas. Selesaikan atau hentikan dulu."
        )
    if await open_revision(session, target.id) is not None:
        raise ConflictException(
            f"{target.name} punya draf pembentukan yang belum selesai. Selesaikan atau buang dulu."
        )
    if len(_instructions(source, target)) > MAX_INSTRUCTIONS:
        raise ConflictException("Cara kerja gabungannya terlalu panjang; ringkas dulu.")
    uploaded = {s.name: len(s.body) for s in await unggahan.active(session, source.id)}
    uploaded |= {s.name: len(s.body) for s in await unggahan.active(session, target.id)}
    if sum(uploaded.values()) > unggahan.MAX_TOTAL:
        raise ConflictException(f"Skill gabungannya terlalu besar untuk {target.name}.")

    moved = [f"Cara kerja dan tujuan {source.name} ditambahkan ke {target.name}."]
    for label, column, model in (
        ("akun aplikasi", VaultAccount.agent_id, VaultAccount),
        ("dokumen", Document.agent_id, Document),
        ("tugas rutin", Schedule.entry_agent_id, Schedule),
        ("skill unggahan", UploadedSkill.agent_id, UploadedSkill),
    ):
        query = select(model.id).where(column == source.id)
        if model is Document:
            query = query.where(Document.deleted_at.is_(None))
        if model is Schedule:
            query = query.where(Schedule.status != "ended")
        if count := len((await session.scalars(query)).all()):
            moved.append(f"{count} {label} pindah.")
    moved.append(f"{source.name} dihapus dan satu slot role kembali. Riwayatnya tetap tercatat.")
    return moved


async def _move_skills(session: AsyncSession, source: Agent, target: Agent) -> None:
    """Keterampilan versi Final role yang dilebur disalin ke versi baru penerima."""
    if source.active_revision_id is None:
        return
    have = await skills_of(session, target.active_revision_id)
    keys = {s.key for s in have}
    order = max((s.sort_order for s in have), default=0)
    columns = [c.name for c in AgentSkill.__table__.columns]
    for skill in await skills_of(session, source.active_revision_id):
        if skill.key in keys:
            continue
        order += 1
        values = {c: getattr(skill, c) for c in columns if c not in ("id", "revision_id")}
        values |= {"sort_order": order}
        session.add(AgentSkill(revision_id=target.active_revision_id, **values))


async def _move_relations(session: AsyncSession, source: Agent, target: Agent) -> None:
    relations = list(
        await session.scalars(
            select(AgentRelation).where(
                AgentRelation.organization_id == source.organization_id,
                AgentRelation.deleted_at.is_(None),
            )
        )
    )
    mine = {source.id, target.id}

    def key(r: AgentRelation, start, end):
        return (start, end, r.target_member_id, r.relation_type, r.flow_id)

    seen = {
        key(r, r.source_agent_id, r.target_agent_id)
        for r in relations
        if r.source_agent_id != source.id and r.target_agent_id != source.id
    }
    for relation in relations:
        ends = (relation.source_agent_id, relation.target_agent_id)
        if source.id not in ends:
            continue
        start = target.id if ends[0] == source.id else ends[0]
        end = target.id if ends[1] == source.id else ends[1]
        # Garis di antara keduanya, atau yang jadi ganda, tidak diperlukan lagi. Alurnya dilepas
        # agar alur itu tidak dianggap rusak.
        if set(ends) == mine or key(relation, start, end) in seen:
            relation.deleted_at, relation.flow_id = utcnow(), None
            continue
        seen.add(key(relation, start, end))
        relation.source_agent_id, relation.target_agent_id = start, end


async def merge(session: AsyncSession, member: CurrentMember, source: Agent, target: Agent) -> None:
    """Pindahkan milik `source` ke `target`, lalu hapus `source`. Tidak commit."""
    await check(session, member, source, target)
    for flow in await _flows(session, source):
        steps, used = [], set()
        for step in flow.steps:
            agent_id = str(target.id) if step["agent_id"] == str(source.id) else step["agent_id"]
            if agent_id not in used:
                steps.append({**step, "agent_id": agent_id})
                used.add(agent_id)
        flow.steps = steps
    await _move_relations(session, source, target)

    target.instructions = _instructions(source, target)
    if source.goal.strip() and source.goal not in target.goal:
        target.goal = f"{target.goal} Juga: {source.goal}".strip()[:MAX_GOAL]
    keys = {item["key"] for item in target.input_spec}
    target.input_spec = [
        *target.input_spec,
        *(item for item in source.input_spec if item["key"] not in keys),
    ]
    target.knowledge_scope = max(target.knowledge_scope, source.knowledge_scope, key=SCOPES.index)
    target.web_search = target.web_search or source.web_search
    await record_manual_version(
        session, target, member.membership.id, member.user.id, f"Digabung dengan {source.name}."
    )
    await _move_skills(session, source, target)

    names = set(
        await session.scalars(select(VaultAccount.name).where(VaultAccount.agent_id == target.id))
    )
    for account in await session.scalars(
        select(VaultAccount).where(VaultAccount.agent_id == source.id)
    ):
        if account.name in names:
            account.name = f"{account.name[:50]} ({source.name[:20]})"
        account.agent_id = target.id
    mine = {s.name for s in await unggahan.listed(session, target.organization_id, target.id)}
    for skill in await session.scalars(
        select(UploadedSkill).where(UploadedSkill.agent_id == source.id)
    ):
        if skill.name in mine:
            await session.delete(skill)
        else:
            skill.agent_id = target.id
    for model in (Document, AppNote, AppPath):
        await session.execute(
            update(model).where(model.agent_id == source.id).values(agent_id=target.id)
        )
    for schedule in await session.scalars(
        select(Schedule).where(Schedule.entry_agent_id == source.id)
    ):
        schedule.entry_agent_id = target.id
        # Yang mengerjakan berubah, jadi izin masuk tersimpan diminta lagi
        if schedule.app:
            schedule.app = {k: v for k, v in schedule.app.items() if k != "access_by"}

    await session.execute(
        update(AgentRevision)
        .where(
            AgentRevision.agent_id == source.id,
            AgentRevision.status.in_(OPEN_REVISION_STATUSES),
        )
        .values(status="discarded", job=None)
    )
    await session.execute(delete(WaRoleSetting).where(WaRoleSetting.agent_id == source.id))
    await session.execute(
        delete(FlowPosition).where(FlowPosition.node_id == source.id)
    )
    source.deleted_at = utcnow()
