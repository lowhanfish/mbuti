"""/api/v1/admin: akun aplikasi, putaran, catatan, dan jalan pintas (kontrak API bagian 22)."""

import logging

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentMember, get_current_member, get_db
from app.api.v1.common import ApiResponse
from app.api.v1.endpoints.admin.kerja_aplikasi import schema, service
from app.services import akuntabilitas
from app.workers.browser import execute_browser_run

logger = logging.getLogger("mbuti.kerja_aplikasi")

router = APIRouter(tags=["Kerja di aplikasi"])


def enqueue(run_id: str | None) -> None:
    """Antrean yang mati tidak menggagalkan permintaan: penjadwal mengirim ulang."""
    if run_id is None:
        return
    try:
        execute_browser_run.apply_async(args=[run_id])
    except Exception:
        logger.exception("Putaran %s gagal dimasukkan ke antrean", run_id)


@router.get("/role/{role_id}/akun-aplikasi", response_model=ApiResponse[schema.AccountList])
async def read_accounts(
    role_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.AccountList]:
    return ApiResponse(data=await service.read_accounts(session, member, role_id))


# Hak akses diperiksa service: penanggung jawab role, pemilik, atau admin
@router.get("/kerja-aplikasi/{run_id}", response_model=ApiResponse[schema.RunDetail])
async def read_run(
    run_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.RunDetail]:
    return ApiResponse(data=await service.read_run(session, member, run_id))


@router.post("/kerja-aplikasi/{run_id}/putuskan", response_model=ApiResponse[schema.RunDetail])
async def decide(
    run_id: str,
    body: schema.DecisionRequest,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.RunDetail]:
    data, run_id = await service.decide(session, member, run_id, body.decision)
    enqueue(run_id)
    message = "Disetujui." if body.decision == "approved" else "Ditolak."
    return ApiResponse(message=message, data=data)


@router.post("/kerja-aplikasi/{run_id}/jawab", response_model=ApiResponse[schema.RunDetail])
async def answer(
    run_id: str,
    body: schema.AnswerRequest,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.RunDetail]:
    data, run_id = await service.answer(session, member, run_id, body.choice, body.text)
    enqueue(run_id)
    return ApiResponse(message="Jawaban dikirim.", data=data)


@router.get("/role/{role_id}/catatan-aplikasi", response_model=ApiResponse[list[schema.NoteItem]])
async def read_notes(
    role_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[list[schema.NoteItem]]:
    return ApiResponse(data=await service.read_notes(session, member, role_id))


@router.put("/catatan-aplikasi/{note_id}", response_model=ApiResponse[schema.NoteItem])
async def update_note(
    note_id: str,
    body: schema.NoteUpdate,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.NoteItem]:
    data = await service.update_note(session, member, note_id, body.text)
    return ApiResponse(message="Catatan disimpan.", data=data)


@router.post("/catatan-aplikasi/{note_id}/hapus", response_model=ApiResponse[None])
async def delete_note(
    note_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[None]:
    await service.delete_note(session, member, note_id)
    return ApiResponse(message="Catatan dihapus.", data=None)


@router.get("/role/{role_id}/jalan-pintas", response_model=ApiResponse[list[schema.PathItem]])
async def read_paths(
    role_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[list[schema.PathItem]]:
    return ApiResponse(data=await service.read_paths(session, member, role_id))


@router.post("/jalan-pintas/{path_id}/hapus", response_model=ApiResponse[None])
async def delete_path(
    path_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[None]:
    await service.delete_path(session, member, path_id)
    return ApiResponse(message="Jalan pintas dihapus.", data=None)


@router.post("/kerja-aplikasi/{run_id}/otp", response_model=ApiResponse[schema.RunDetail])
async def send_otp(
    run_id: str,
    body: schema.OtpRequest,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.RunDetail]:
    data = await service.send_otp(session, member, run_id, body.code.get_secret_value())
    return ApiResponse(message="Kode dikirim.", data=data)


@router.post("/kerja-aplikasi/{run_id}/hentikan", response_model=ApiResponse[schema.RunDetail])
async def stop(
    run_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> ApiResponse[schema.RunDetail]:
    data = await service.stop(session, member, run_id)
    return ApiResponse(message="Putaran dihentikan.", data=data)


@router.get("/kerja-aplikasi/{run_id}/berkas/{file_id}", response_class=FileResponse)
async def run_file(
    run_id: str,
    file_id: str,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> FileResponse:
    path, name, media = await service.run_file(session, member, run_id, file_id)
    await akuntabilitas.log_download(session, member, "aplikasi", file_id, name)
    # Selalu diunduh, tidak pernah ditampilkan sebagai halaman
    return FileResponse(
        path,
        media_type=media,
        filename=name,
        headers={"Cache-Control": "private, no-cache", "X-Content-Type-Options": "nosniff"},
    )


@router.get("/kerja-aplikasi/{run_id}/bukti/{number}", response_class=FileResponse)
async def evidence(
    run_id: str,
    number: int,
    member: CurrentMember = Depends(get_current_member),
    session: AsyncSession = Depends(get_db),
) -> FileResponse:
    path = await service.evidence_file(session, member, run_id, number)
    return FileResponse(
        path,
        media_type="image/webp",
        headers={"Cache-Control": "private, max-age=3600", "X-Content-Type-Options": "nosniff"},
    )
