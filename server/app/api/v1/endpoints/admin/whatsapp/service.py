import uuid

import segno
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.api.v1.common import parse_id
from app.api.v1.endpoints.admin.whatsapp import schema
from app.core.config import settings
from app.core.exceptions import (
    ForbiddenException,
    NotFoundException,
    UnprocessableEntityException,
)
from app.db.session import session_factory
from app.models import (
    Agent,
    Membership,
    Task,
    User,
    WaMessage,
    WaNumber,
    WaRequest,
    WaRoleSetting,
)
from app.services.engine.views import MANAGERS
from app.services.wa import masuk, verifikasi
from app.services.wa.channel import ChannelError, GatewayChannel, Inbound
from app.services.wa.phone import InvalidPhone, normalize

NOT_FOUND = "Nomor tidak ditemukan."


def _is_manager(member: CurrentMember) -> bool:
    return member.access_role in MANAGERS


def _number_item(number: WaNumber, name: str, mine: bool) -> schema.NumberItem:
    return schema.NumberItem(
        id=str(number.id),
        member_id=str(number.member_id),
        member_name=name,
        phone=number.phone,
        label=number.label,
        status=number.status,
        verified_at=number.verified_at,
        is_mine=mine,
    )


async def _member_names(session: AsyncSession, ids: set[uuid.UUID]) -> dict[uuid.UUID, str]:
    rows = await session.execute(
        select(Membership.id, User.full_name)
        .join(User, User.id == Membership.user_id)
        .where(Membership.id.in_(ids))
    )
    return {row.id: row.full_name for row in rows}


async def read_summary(session: AsyncSession, member: CurrentMember) -> schema.Summary:
    query = select(WaNumber).where(WaNumber.organization_id == member.organization_id)
    if not _is_manager(member):
        query = query.where(WaNumber.member_id == member.membership.id)
    numbers = list(await session.scalars(query.order_by(WaNumber.created_at)))
    names = await _member_names(session, {n.member_id for n in numbers})

    agents = list(
        await session.scalars(
            select(Agent)
            .where(Agent.organization_id == member.organization_id, Agent.deleted_at.is_(None))
            .order_by(Agent.name)
        )
    )
    owner_names = await _member_names(
        session, {a.owner_member_id for a in agents if a.owner_member_id}
    )
    settings_by_agent = {
        s.agent_id: s
        for s in await session.scalars(
            select(WaRoleSetting).where(WaRoleSetting.organization_id == member.organization_id)
        )
    }
    phones = {
        n.id: n.phone
        for n in await session.scalars(
            select(WaNumber).where(WaNumber.organization_id == member.organization_id)
        )
    }
    roles = []
    for agent in agents:
        rule = settings_by_agent.get(agent.id)
        mine = agent.owner_member_id == member.membership.id
        roles.append(
            schema.RoleRule(
                agent_id=str(agent.id),
                agent_name=agent.name,
                agent_title=agent.title,
                owner_member_id=str(agent.owner_member_id) if agent.owner_member_id else None,
                owner_name=owner_names.get(agent.owner_member_id),
                number_id=str(rule.number_id) if rule and rule.number_id else None,
                number_phone=phones.get(rule.number_id) if rule and rule.number_id else None,
                owner_gate=bool(rule and rule.owner_gate),
                can_edit=_is_manager(member) or mine,
            )
        )
    open_requests = await session.scalar(
        select(func.count())
        .select_from(WaRequest)
        .where(WaRequest.organization_id == member.organization_id, WaRequest.status == "open")
    )
    return schema.Summary(
        channel=settings.WA_CHANNEL,
        simulator=settings.WA_CHANNEL == "mock" and settings.APP_ENV != "production",
        numbers=[
            _number_item(n, names.get(n.member_id, ""), n.member_id == member.membership.id)
            for n in numbers
        ],
        roles=roles,
        open_requests=open_requests,
    )


async def _own_number(session: AsyncSession, member: CurrentMember, number_id: str) -> WaNumber:
    number = await session.scalar(
        select(WaNumber).where(
            WaNumber.id == parse_id(number_id, NOT_FOUND),
            WaNumber.organization_id == member.organization_id,
        )
    )
    if number is None:
        raise NotFoundException(NOT_FOUND)
    if number.member_id != member.membership.id:
        raise ForbiddenException("Nomor ini milik anggota lain.")
    return number


async def add_number(session: AsyncSession, member: CurrentMember, body: schema.NumberCreate):
    if member.access_role == "viewer":
        raise ForbiddenException("Pemantau tidak bisa memakai persetujuan.")
    number = await verifikasi.add_number(session, member.membership, body.phone, body.label)
    await session.commit()
    return _number_item(number, member.user.full_name, True)


async def verify_number(
    session: AsyncSession, member: CurrentMember, number_id: str, body: schema.NumberVerify
):
    number = await _own_number(session, member, number_id)
    await verifikasi.confirm(session, number, body.code)
    await session.commit()
    return _number_item(number, member.user.full_name, True)


async def resend_code(session: AsyncSession, member: CurrentMember, number_id: str) -> None:
    number = await _own_number(session, member, number_id)
    await verifikasi.resend(session, number)
    await session.commit()


async def delete_number(session: AsyncSession, member: CurrentMember, number_id: str) -> None:
    number = await _own_number(session, member, number_id)
    await session.delete(number)
    await session.commit()


async def update_role(
    session: AsyncSession, member: CurrentMember, role_id: str, body: schema.RoleRuleUpdate
) -> None:
    agent = await session.scalar(
        select(Agent).where(
            Agent.id == parse_id(role_id, "Role tidak ditemukan."),
            Agent.organization_id == member.organization_id,
            Agent.deleted_at.is_(None),
        )
    )
    if agent is None:
        raise NotFoundException("Role tidak ditemukan.")
    if not _is_manager(member) and agent.owner_member_id != member.membership.id:
        raise ForbiddenException("Hanya penanggung jawab role atau admin yang bisa mengubahnya.")
    number_id = None
    if body.number_id:
        number = await session.scalar(
            select(WaNumber).where(
                WaNumber.id == parse_id(body.number_id, NOT_FOUND),
                WaNumber.organization_id == member.organization_id,
            )
        )
        if number is None:
            raise NotFoundException(NOT_FOUND)
        if number.status != "verified":
            raise UnprocessableEntityException("Nomor belum diverifikasi.")
        if agent.owner_member_id and number.member_id != agent.owner_member_id:
            raise UnprocessableEntityException("Nomor harus milik penanggung jawab role.")
        number_id = number.id
    rule = await session.get(WaRoleSetting, agent.id)
    if rule is None:
        rule = WaRoleSetting(agent_id=agent.id, organization_id=agent.organization_id)
        session.add(rule)
    rule.number_id = number_id
    rule.owner_gate = body.owner_gate
    await session.commit()


async def read_requests(session: AsyncSession, member: CurrentMember, status: str):
    query = (
        select(WaRequest, Task.title, Agent.name)
        .join(Task, Task.id == WaRequest.task_id)
        .outerjoin(Agent, Agent.id == WaRequest.agent_id)
        .where(WaRequest.organization_id == member.organization_id)
        .order_by(WaRequest.created_at.desc())
        .limit(100)
    )
    if status != "all":
        query = query.where(WaRequest.status == status)
    if not _is_manager(member):
        query = query.where(WaRequest.member_id == member.membership.id)
    rows = (await session.execute(query)).all()
    names = await _member_names(session, {r.WaRequest.member_id for r in rows})
    return [
        schema.RequestItem(
            id=str(r.WaRequest.id),
            approval_id=str(r.WaRequest.approval_id),
            code=r.WaRequest.code,
            task_id=str(r.WaRequest.task_id),
            task_title=r.title,
            agent_name=r.name or "",
            member_name=names.get(r.WaRequest.member_id, ""),
            version=r.WaRequest.version,
            status=r.WaRequest.status,
            reminders=r.WaRequest.reminders,
            created_at=r.WaRequest.created_at,
            decided_at=r.WaRequest.decided_at,
        )
        for r in rows
    ]


async def read_messages(session: AsyncSession, member: CurrentMember):
    rows = (
        await session.execute(
            select(WaMessage, WaRequest.code)
            .outerjoin(WaRequest, WaRequest.id == WaMessage.request_id)
            .where(WaMessage.organization_id == member.organization_id)
            .order_by(WaMessage.created_at.desc())
            .limit(100)
        )
    ).all()
    return [
        schema.MessageItem(
            id=str(r.WaMessage.id),
            direction=r.WaMessage.direction,
            phone=r.WaMessage.phone,
            body=r.WaMessage.body,
            status=r.WaMessage.status,
            outcome=r.WaMessage.outcome,
            provider_ref=r.WaMessage.provider_ref,
            request_code=r.code,
            created_at=r.WaMessage.created_at,
        )
        for r in rows
    ]


async def simulate(body: schema.SimulatedIncoming) -> schema.SimulatedResult:
    """Meniru pesan masuk pada kanal tiruan, lewat jalur baca yang sama dengan kanal sungguhan."""
    if settings.WA_CHANNEL != "mock" or settings.APP_ENV == "production":
        raise ForbiddenException("Simulasi hanya tersedia pada kanal tiruan.")
    try:
        phone = normalize(body.phone)
    except InvalidPhone as exc:
        raise UnprocessableEntityException(str(exc)) from exc
    reply = await masuk.handle(
        session_factory,
        Inbound(phone, body.text, f"mock-in-{uuid.uuid4().hex[:12]}", body.reply_to_ref),
        "mock",
    )
    return schema.SimulatedResult(reply=reply, handled=reply is not None)


async def gateway_status(channel: GatewayChannel | None = None) -> schema.GatewayStatus:
    """Keadaan nomor gateway (kanal tidak resmi) dan QR untuk menautkannya dari halaman admin."""
    if settings.WA_CHANNEL != "unofficial":
        raise UnprocessableEntityException("Nomor gateway hanya ada pada kanal tidak resmi.")
    try:
        status = await (channel or GatewayChannel()).status()
    except ChannelError:
        return schema.GatewayStatus(state="offline", phone=None, qr_svg=None)
    if status.connected:
        return schema.GatewayStatus(state="connected", phone=status.phone, qr_svg=None)
    if not status.qr:
        return schema.GatewayStatus(state="starting", phone=None, qr_svg=None)
    qr_svg = segno.make(status.qr, error="l").svg_data_uri(scale=6, border=2, light="white")
    return schema.GatewayStatus(state="waiting", phone=None, qr_svg=qr_svg)
