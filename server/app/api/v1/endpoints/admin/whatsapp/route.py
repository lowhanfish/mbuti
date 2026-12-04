"""/api/v1/admin/whatsapp (kontrak bagian 22)."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember, get_current_member, get_db, require_manager
from app.api.v1.common import ApiResponse
from app.api.v1.endpoints.admin.whatsapp import schema, service

router = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])


@router.get("", response_model=ApiResponse[schema.Summary])
async def read_summary(
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.Summary]:
    return ApiResponse(data=await service.read_summary(session, member))


@router.post(
    "/nomor", response_model=ApiResponse[schema.NumberItem], status_code=status.HTTP_201_CREATED
)
async def add_number(
    body: schema.NumberCreate,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.NumberItem]:
    data = await service.add_number(session, member, body)
    return ApiResponse(statusCode=201, message="Kode verifikasi dikirim ke nomor itu.", data=data)


@router.post("/nomor/{number_id}/verifikasi", response_model=ApiResponse[schema.NumberItem])
async def verify_number(
    number_id: str,
    body: schema.NumberVerify,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.NumberItem]:
    data = await service.verify_number(session, member, number_id, body)
    return ApiResponse(message="Nomor terverifikasi.", data=data)


@router.post("/nomor/{number_id}/kirim-ulang", response_model=ApiResponse[None])
async def resend_code(
    number_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[None]:
    await service.resend_code(session, member, number_id)
    return ApiResponse(message="Kode baru dikirim.", data=None)


@router.delete("/nomor/{number_id}", response_model=ApiResponse[None])
async def delete_number(
    number_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[None]:
    await service.delete_number(session, member, number_id)
    return ApiResponse(message="Nomor dihapus.", data=None)


@router.put("/role/{role_id}", response_model=ApiResponse[None])
async def update_role(
    role_id: str,
    body: schema.RoleRuleUpdate,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[None]:
    await service.update_role(session, member, role_id, body)
    return ApiResponse(message="Aturan WhatsApp role tersimpan.", data=None)


@router.get("/permintaan", response_model=ApiResponse[list[schema.RequestItem]])
async def read_requests(
    status: str = "open",
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[list[schema.RequestItem]]:
    return ApiResponse(data=await service.read_requests(session, member, status))


@router.get("/pesan", response_model=ApiResponse[list[schema.MessageItem]])
async def read_messages(
    member: CurrentMember = Depends(require_manager),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[list[schema.MessageItem]]:
    return ApiResponse(data=await service.read_messages(session, member))


@router.get("/gateway", response_model=ApiResponse[schema.GatewayStatus])
async def read_gateway(
    member: CurrentMember = Depends(require_manager),
) -> ApiResponse[schema.GatewayStatus]:
    return ApiResponse(data=await service.gateway_status())


@router.post("/tiruan/masuk", response_model=ApiResponse[schema.SimulatedResult])
async def simulate_incoming(
    body: schema.SimulatedIncoming,
    member: CurrentMember = Depends(require_manager),
) -> ApiResponse[schema.SimulatedResult]:
    return ApiResponse(data=await service.simulate(body))
