"""
Rencana berbeberapa langkah dari manajer: role baru dan alurnya (PLANNING 0.23l, tahap 2).

Model mengusulkan; di sini diperiksa (`build`) lalu, sesudah disetujui, dibuat (`create`).
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.core.exceptions import ConflictException
from app.models import Agent, AgentRelation, ManagerFlow
from app.models.base import utcnow
from app.services.appearance import avatar_from_seed
from app.services.formation.versions import record_manual_version

WORK, REVIEW = "work", "review"
MAX_STEPS = 6
# Role ringkas boleh melengkapi narasi; angka, tanggal, dan nama tetap tidak boleh dikarang
NEW_ROLE_MODE = "complete"
FINAL_QUESTION = "Mohon setujui hasil akhirnya."
MANAGER_ONLY = "Role dan alur baru hanya bisa dibuat pemilik atau admin organisasi."


class Invalid(ValueError):
    """Rencana tidak bisa dipakai; pesannya ditampilkan kepada pengguna."""


def _text(value, limit: int) -> str:
    return " ".join(str(value or "").split())[:limit]


async def live_roles(session: AsyncSession, organization_id: uuid.UUID) -> list[Agent]:
    """Semua role yang belum dihapus, termasuk draf: namanya tidak boleh dipakai lagi."""
    return list(
        await session.scalars(
            select(Agent).where(
                Agent.organization_id == organization_id, Agent.deleted_at.is_(None)
            )
        )
    )


async def build(session: AsyncSession, member: CurrentMember, data: dict) -> dict:
    """
    Rencana model menjadi {name, description, final_approval, new_roles, steps}. Syaratnya: role
    benar ada atau ikut diusulkan, langkah pertama mengerjakan, pemeriksa bukan pembuatnya, dan
    satu role hanya satu kali.
    """
    plan = data.get("plan") or {}
    existing = {a.name.lower(): a for a in await live_roles(session, member.organization_id)}
    proposed = {}
    for item in plan.get("new_roles") or []:
        name = _text(item.get("name"), 60)
        role = {
            "name": name,
            "title": _text(item.get("title"), 100),
            "goal": _text(item.get("goal"), 500),
            "instructions": str(item.get("instructions") or "").strip()[:4000],
        }
        if len(name) < 2 or len(role["title"]) < 2 or len(role["goal"]) < 10:
            raise Invalid("Rencana role belum lengkap. Coba jelaskan lagi pekerjaannya.")
        if name.lower() in existing or name.lower() in proposed:
            raise Invalid(f"Nama role {name} sudah dipakai. Minta saya memakai nama lain.")
        proposed[name.lower()] = role
    steps, used = [], set()
    for item in plan.get("steps") or []:
        key = _text(item.get("role"), 60).lower()
        action = REVIEW if item.get("action") == REVIEW else WORK
        if key in proposed:
            role = proposed[key]
            step = {"name": role["name"], "title": role["title"], "agent_id": None}
        elif key in existing and existing[key].status == "active":
            agent = existing[key]
            step = {"name": agent.name, "title": agent.title, "agent_id": str(agent.id)}
        else:
            raise Invalid(f"Role {item.get('role')} belum ada atau belum aktif.")
        if key in used:
            raise Invalid("Satu role hanya satu langkah; pemeriksa harus role yang lain.")
        used.add(key)
        if action == REVIEW and (not steps or steps[-1]["action"] != WORK):
            raise Invalid("Pemeriksaan harus sesudah langkah yang menghasilkan sesuatu.")
        steps.append({**step, "action": action})
    if not steps or len(steps) > MAX_STEPS:
        raise Invalid(f"Alur harus berisi 1 sampai {MAX_STEPS} langkah.")
    new_roles = [role for key, role in proposed.items() if key in used]
    name = _text(plan.get("name"), 80) or "Alur kerja"
    return {
        "name": name,
        "description": _text(plan.get("description"), 300),
        "final_approval": bool(plan.get("final_approval", True)),
        "new_roles": new_roles,
        "steps": steps,
    }


async def saved(session: AsyncSession, organization_id: uuid.UUID) -> list[dict]:
    """Alur tersimpan yang masih utuh: semua role aktif dan relasinya belum dihapus."""
    flows = list(
        await session.scalars(
            select(ManagerFlow)
            .where(ManagerFlow.organization_id == organization_id, ManagerFlow.deleted_at.is_(None))
            .order_by(ManagerFlow.created_at)
        )
    )
    if not flows:
        return []
    active = {
        str(a.id): a for a in await live_roles(session, organization_id) if a.status == "active"
    }
    broken = set(
        await session.scalars(
            select(AgentRelation.flow_id).where(
                AgentRelation.flow_id.in_([f.id for f in flows]),
                AgentRelation.deleted_at.is_not(None),
            )
        )
    )
    found = []
    for flow in flows:
        if flow.id in broken or any(s["agent_id"] not in active for s in flow.steps):
            continue
        steps = [
            {
                "name": active[s["agent_id"]].name,
                "title": active[s["agent_id"]].title,
                "agent_id": s["agent_id"],
                "action": s["action"],
            }
            for s in flow.steps
        ]
        found.append(
            {
                "id": str(flow.id),
                "name": flow.name,
                "description": flow.description,
                "final_approval": flow.final_approval,
                "new_roles": [],
                "steps": steps,
            }
        )
    return found


def describe(plan: dict) -> str:
    """Satu baris urutan alur, untuk model."""
    parts = [
        f"{s['name']} ({'memeriksa' if s['action'] == REVIEW else 'mengerjakan'})"
        for s in plan["steps"]
    ]
    if plan["final_approval"]:
        parts.append("persetujuan pengguna")
    return " -> ".join(parts)


async def create(
    session: AsyncSession, member: CurrentMember, plan: dict
) -> tuple[uuid.UUID, uuid.UUID]:
    """Buat role baru, alur, dan relasinya. Tidak commit. Mengembalikan (role pertama, alur)."""
    if member.access_role not in ("owner", "admin"):
        raise ConflictException(MANAGER_ONLY)
    organization_id, member_id = member.organization_id, member.membership.id
    existing = {a.name.lower() for a in await live_roles(session, organization_id)}
    ids = {}
    for role in plan["new_roles"]:
        if role["name"].lower() in existing:
            raise ConflictException(f"Nama role {role['name']} sudah dipakai.")
        agent = Agent(
            organization_id=organization_id,
            name=role["name"],
            title=role["title"],
            goal=role["goal"],
            instructions=role["instructions"],
            status="active",
            owner_member_id=member_id,
            avatar=avatar_from_seed(role["name"]),
            knowledge_scope="organization",
            web_search=False,
            compose_mode=NEW_ROLE_MODE,
            created_by=member.user.id,
        )
        session.add(agent)
        await session.flush()
        await record_manual_version(
            session, agent, member_id, member.user.id, "Disusun manajer dan disetujui."
        )
        ids[role["name"].lower()] = str(agent.id)
    steps = [
        {"agent_id": s["agent_id"] or ids[s["name"].lower()], "action": s["action"]}
        for s in plan["steps"]
    ]
    # Alur bernama sama digantikan; relasinya tetap untuk tugas yang sedang berjalan
    for old in await session.scalars(
        select(ManagerFlow).where(
            ManagerFlow.organization_id == organization_id,
            ManagerFlow.deleted_at.is_(None),
            ManagerFlow.name.ilike(plan["name"].replace("%", "").replace("_", " ")),
        )
    ):
        old.deleted_at = utcnow()
    flow = ManagerFlow(
        id=uuid.uuid4(),
        organization_id=organization_id,
        name=plan["name"],
        description=plan["description"],
        steps=steps,
        final_approval=plan["final_approval"],
        created_by_member_id=member_id,
    )
    session.add(flow)
    await session.flush()

    def relation(source: str, relation_type: str, label: str, **target) -> None:
        session.add(
            AgentRelation(
                organization_id=organization_id,
                flow_id=flow.id,
                source_agent_id=uuid.UUID(source),
                relation_type=relation_type,
                label=label[:60],
                created_by=member.user.id,
                **target,
            )
        )

    for before, step in zip(steps, steps[1:], strict=False):
        review = step["action"] == REVIEW
        relation(
            before["agent_id"],
            "review" if review else "handoff",
            plan["name"],
            target_agent_id=uuid.UUID(step["agent_id"]),
            expected_output="" if review else "Lanjutkan pekerjaan dari tahap sebelumnya.",
        )
    if plan["final_approval"]:
        relation(
            steps[-1]["agent_id"],
            "escalate",
            "Persetujuan hasil akhir",
            target_member_id=member_id,
            expected_output=FINAL_QUESTION,
        )
    await session.flush()
    return uuid.UUID(steps[0]["agent_id"]), flow.id


async def find(session: AsyncSession, organization_id: uuid.UUID, flow_id: str) -> dict:
    """Alur tersimpan yang masih utuh, untuk dijalankan sesudah disetujui."""
    for flow in await saved(session, organization_id):
        if flow["id"] == flow_id:
            return flow
    raise ConflictException("Alur itu sudah berubah. Minta saya menyusunnya lagi.")
