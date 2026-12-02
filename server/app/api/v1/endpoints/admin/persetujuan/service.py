from sqlalchemy import false, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.api.v1.common import Paging, parse_id
from app.api.v1.endpoints.admin.persetujuan.schema import Decision
from app.models import Approval, Task
from app.services.engine import app_work, approvals
from app.services.engine.approvals import NOT_FOUND
from app.services.engine.views import MANAGERS, ApprovalItem, approval_items


def visible_filters(member: CurrentMember) -> list:
    """Permintaan di organisasi ini yang boleh diputuskan pengguna."""
    in_organisation = Approval.task_id.in_(
        select(Task.id).where(Task.organization_id == member.organization_id)
    )
    if member.access_role in MANAGERS:
        return [in_organisation]
    if member.access_role == "viewer":
        return [false()]
    return [in_organisation, Approval.requested_from_member_id == member.membership.id]


async def count_pending(session: AsyncSession, member: CurrentMember) -> int:
    return await session.scalar(
        select(func.count())
        .select_from(Approval)
        .where(*visible_filters(member), Approval.status == "pending")
    )


async def read_approvals(
    session: AsyncSession, member: CurrentMember, status: str, page: Paging
) -> tuple[int, list[ApprovalItem]]:
    pending = Approval.status == "pending"
    filters = [*visible_filters(member), pending if status == "pending" else ~pending]
    total = await session.scalar(select(func.count()).select_from(Approval).where(*filters))
    ids = list(
        await session.scalars(
            select(Approval.id)
            .where(*filters)
            .order_by(
                func.coalesce(Approval.decided_at, Approval.created_at).desc(), Approval.seq.desc()
            )
            .offset(page.skip)
            .limit(page.limit)
        )
    )
    if not ids:
        return total, []
    pairs = await approval_items(session, Approval.id.in_(ids))
    await app_work.hide_approvals(session, pairs, member.access_role, member.membership.id)
    found = {a.id: item for a, item in pairs}
    return total, [found[i] for i in ids]


async def decide(
    session: AsyncSession, member: CurrentMember, approval_id: str, body: Decision
) -> ApprovalItem:
    wanted = parse_id(approval_id, NOT_FOUND)
    await approvals.apply_decision(
        session,
        member.organization_id,
        member.membership,
        wanted,
        body.decision,
        body.comment,
    )
    pairs = await approval_items(session, Approval.id == wanted)
    await app_work.hide_approvals(session, pairs, member.access_role, member.membership.id)
    return pairs[0][1]
