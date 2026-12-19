"""/api/v1/admin/skill: skill organisasi (PLANNING 0.19). Hanya pemilik dan admin."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember, get_db, require_manager
from app.api.v1.common import ApiResponse
from app.api.v1.endpoints.admin.pembentukan.schema import OrgSkillUpload, UploadedSkillItem
from app.api.v1.endpoints.admin.skill import service

router = APIRouter(prefix="/skill", tags=["Skill organisasi"])
Manager = Depends(require_manager)
Session = Depends(get_db)


@router.get("", response_model=ApiResponse[list[UploadedSkillItem]])
async def read(member: CurrentMember = Manager, session: AsyncSession = Session):
    return ApiResponse(data=await service.read(session, member))


@router.post("", response_model=ApiResponse[UploadedSkillItem], status_code=status.HTTP_201_CREATED)
async def upload(
    body: OrgSkillUpload, member: CurrentMember = Manager, session: AsyncSession = Session
):
    data = await service.upload(session, member, body)
    message = "Skill diunggah. Tinjau, lalu setujui."
    return ApiResponse(statusCode=201, message=message, data=data)


@router.post("/{skill_id}/setujui", response_model=ApiResponse[UploadedSkillItem])
async def approve(skill_id: str, member: CurrentMember = Manager, session: AsyncSession = Session):
    data = await service.approve(session, member, skill_id)
    return ApiResponse(message=f'Skill "{data.name}" aktif.', data=data)


@router.delete("/{skill_id}", response_model=ApiResponse[None])
async def delete(skill_id: str, member: CurrentMember = Manager, session: AsyncSession = Session):
    await service.delete(session, member, skill_id)
    return ApiResponse(message="Skill dihapus.", data=None)
