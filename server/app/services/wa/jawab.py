"""
Pertanyaan role yang bekerja di aplikasi, dijawab lewat WhatsApp.

Jawaban dikenali dari balasan (reply) pada pesan pertanyaannya, dari #JAWAB-K015, atau dari
pesan biasa bila pertanyaan itu satu-satunya yang menunggu dan pesan terakhir MBUTI ke nomor ini
adalah pertanyaan itu. Pertanyaan fungsi tombol hanya dijawab dengan nomor pilihan.
"""

import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import AppException
from app.models import Agent, Approval, User, WaMessage, WaRequest
from app.services.wa import pahami, parse, permintaan

ANSWER_TAG = re.compile(
    r"#\s*jawab\s*[-_:]?\s*(k\d{3,})\s*[:\-]?\s*(.*)", re.IGNORECASE | re.DOTALL
)
NUMBER = re.compile(r"\s*(\d{1,2})\s*\.?\s*")
MAX_ANSWER = 500


async def _asked(session: AsyncSession, request: WaRequest | None) -> Approval | None:
    if request is None:
        return None
    approval = await session.get(Approval, request.approval_id)
    return approval if approval is not None and permintaan.is_question(approval) else None


async def find(
    session: AsyncSession, member_id, phone: str, inbound
) -> tuple[WaRequest, Approval, str] | None:
    """Pertanyaan yang dijawab pesan ini beserta jawabannya, atau None bila bukan jawaban."""
    text = (inbound.text or "").strip()
    tagged = ANSWER_TAG.search(text)
    if tagged:
        request = await session.scalar(
            select(WaRequest).where(
                WaRequest.code == tagged.group(1).upper(), WaRequest.member_id == member_id
            )
        )
        approval = await _asked(session, request)
        return (request, approval, tagged.group(2).strip()) if approval else None
    if inbound.reply_to_ref:
        request = await session.scalar(
            select(WaRequest)
            .join(WaMessage, WaMessage.request_id == WaRequest.id)
            .where(
                WaMessage.provider_ref == inbound.reply_to_ref,
                WaMessage.direction == "out",
                WaRequest.member_id == member_id,
            )
            .order_by(WaMessage.created_at.desc())
            .limit(1)
        )
        approval = await _asked(session, request)
        return (request, approval, text) if approval else None
    if parse.TAG.search(text) or parse.CODE.search(text):
        return None
    waiting = await permintaan.open_for_member(session, member_id)
    if len(waiting) != 1:
        return None
    approval = await _asked(session, waiting[0])
    if approval is None:
        return None
    # Pesan biasa hanya dianggap jawaban bila percakapan terakhir memang pertanyaan ini
    last = await session.scalar(
        select(WaMessage.request_id)
        .where(WaMessage.direction == "out", WaMessage.phone == phone)
        .order_by(WaMessage.created_at.desc())
        .limit(1)
    )
    return (waiting[0], approval, text) if last == waiting[0].id else None


async def apply(
    session: AsyncSession, member, request: WaRequest, approval: Approval, text: str
) -> tuple[str, str]:
    """Teruskan jawaban ke putarannya. Putaran dimasukkan antrean sesudah pesan disimpan."""
    # Diimpor di sini: layanan kerja aplikasi ikut memuat mesin yang memuat modul WhatsApp
    from app.api.deps import CurrentMember  # noqa: PLC0415
    from app.api.v1.endpoints.admin.kerja_aplikasi import service  # noqa: PLC0415

    code = request.code
    session.info["wa_request_id"] = request.id
    if request.status != "open":
        return f"Pertanyaan {code} sudah dijawab atau tidak berlaku lagi.", "closed"
    follow = approval.follow_up or {}
    labels = {c["no"]: c["label"] for c in follow.get("choices") or []}
    choice = None
    picked = NUMBER.fullmatch(text)
    if picked and int(picked.group(1)) in labels:
        choice, text = int(picked.group(1)), ""
    if follow.get("question_kind") == "button" and choice is None and text:
        # Balasan bebas dipahami model; hanya bila yakin, kalau tidak pemilik diminta memilih nomor
        choice = await pahami.pick(text, approval.question or "", labels)
        text = "" if choice is not None else text
    if follow.get("question_kind") == "button" and choice is None:
        options = "\n".join(f"{no}. {label}" for no, label in labels.items())
        return f"Untuk {code}, balas dengan nomor pilihannya:\n{options}", "clarify"
    if not text and choice is None:
        return (
            f"Jawaban untuk {code} masih kosong. Balas pesan pertanyaannya dengan jawaban Anda.",
            ("clarify"),
        )
    user = await session.get(User, member.user_id)
    try:
        await service.answer(
            session, CurrentMember(user, member), follow["run_id"], choice, text[:MAX_ANSWER]
        )
    except AppException as exc:
        await session.rollback()
        return f"Jawaban untuk {code} belum bisa diteruskan: {exc.message}", "refused"
    session.info["wa_run_enqueue"] = follow["run_id"]
    agent = await session.get(Agent, request.agent_id) if request.agent_id else None
    name = agent.name if agent else "Role"
    return f"Jawaban untuk {code} diteruskan ke {name}. {name} melanjutkan pekerjaannya.", "answer"
