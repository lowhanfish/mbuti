"""Skill organisasi: berlaku untuk semua role yang punya akun aplikasinya."""

from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember
from app.api.v1.common import parse_id
from app.api.v1.endpoints.admin.pembentukan.schema import OrgSkillUpload, UploadedSkillItem
from app.api.v1.endpoints.admin.pembentukan.service import _uploaded_item
from app.core.exceptions import UnprocessableEntityException
from app.models import UploadedSkill
from app.services.formation import unggahan
from app.services.vault.addresses import origin_of


async def read(session: AsyncSession, member: CurrentMember) -> list[UploadedSkillItem]:
    skills = await unggahan.listed(session, member.organization_id, None)
    return [_uploaded_item(skill) for skill in skills]


async def upload(
    session: AsyncSession, member: CurrentMember, body: OrgSkillUpload
) -> UploadedSkillItem:
    try:
        origin = origin_of(body.app_url)
    except ValueError as error:
        raise UnprocessableEntityException(str(error)) from error
    skill = await unggahan.store(
        session,
        member.organization_id,
        member.membership.id,
        body.filename,
        body.content,
        app_origin=origin,
    )
    item = _uploaded_item(skill)
    await session.commit()
    return item


async def _find(session: AsyncSession, member: CurrentMember, skill_id: str) -> UploadedSkill:
    identifier = parse_id(skill_id, unggahan.NOT_FOUND)
    return await unggahan.find(session, member.organization_id, None, identifier)


async def approve(session: AsyncSession, member: CurrentMember, skill_id: str) -> UploadedSkillItem:
    skill = await _find(session, member, skill_id)
    await unggahan.approve(session, skill, member.membership.id)
    item = _uploaded_item(skill)
    await session.commit()
    return item


async def delete(session: AsyncSession, member: CurrentMember, skill_id: str) -> None:
    await session.delete(await _find(session, member, skill_id))
    await session.commit()
