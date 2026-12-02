"""Verifikasi nomor: kode enam angka dikirim ke nomor itu sendiri dan dimasukkan di aplikasi."""

import datetime
import hashlib
import hmac
import secrets
import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import ConflictException, UnprocessableEntityException
from app.models import Membership, WaNumber
from app.models.base import utcnow
from app.services.wa import outbox
from app.services.wa.phone import InvalidPhone, normalize

MAX_NUMBERS = 5


def _digest(code: str, number_id: uuid.UUID) -> str:
    return hashlib.sha256(f"{number_id}:{code}".encode()).hexdigest()


async def _send_code(session: AsyncSession, number: WaNumber) -> None:
    code = f"{secrets.randbelow(10**6):06d}"
    number.code_hash = _digest(code, number.id)
    number.code_expires_at = utcnow() + datetime.timedelta(minutes=settings.WA_VERIFY_TTL_MINUTES)
    number.attempts = 0
    outbox.queue(
        session,
        number.organization_id,
        number.phone,
        f"[MBUTI] Kode verifikasi nomor WhatsApp: {code}. Berlaku {settings.WA_VERIFY_TTL_MINUTES} "
        "menit. Jangan dibagikan kepada siapa pun.",
    )


async def add_number(
    session: AsyncSession, member: Membership, raw_phone: str, label: str
) -> WaNumber:
    try:
        phone = normalize(raw_phone)
    except InvalidPhone as exc:
        raise UnprocessableEntityException(str(exc)) from exc
    taken = await session.scalar(
        select(WaNumber.id).where(WaNumber.phone == phone, WaNumber.status == "verified")
    )
    if taken:
        raise ConflictException("Nomor ini sudah terverifikasi atas nama anggota lain.")
    count = await session.scalar(
        select(func.count()).select_from(WaNumber).where(WaNumber.member_id == member.id)
    )
    if count >= MAX_NUMBERS:
        raise ConflictException(f"Paling banyak {MAX_NUMBERS} nomor per anggota.")
    number = await session.scalar(
        select(WaNumber).where(WaNumber.member_id == member.id, WaNumber.phone == phone)
    )
    if number is None:
        number = WaNumber(
            id=uuid.uuid4(),
            organization_id=member.organization_id,
            member_id=member.id,
            phone=phone,
            label=label[:60],
        )
        session.add(number)
        await session.flush()
    await _send_code(session, number)
    return number


async def resend(session: AsyncSession, number: WaNumber) -> None:
    if number.status == "verified":
        raise ConflictException("Nomor ini sudah terverifikasi.")
    await _send_code(session, number)


async def confirm(session: AsyncSession, number: WaNumber, code: str) -> None:
    if number.status == "verified":
        return
    if (
        number.code_hash is None
        or number.code_expires_at is None
        or number.code_expires_at < utcnow()
    ):
        raise UnprocessableEntityException("Kode kedaluwarsa. Minta kode baru.")
    if number.attempts >= settings.WA_VERIFY_MAX_ATTEMPTS:
        raise UnprocessableEntityException("Terlalu banyak percobaan. Minta kode baru.")
    number.attempts += 1
    if not hmac.compare_digest(number.code_hash, _digest(code.strip(), number.id)):
        await session.commit()
        raise UnprocessableEntityException("Kode salah.")
    taken = await session.scalar(
        select(WaNumber.id).where(
            WaNumber.phone == number.phone, WaNumber.status == "verified", WaNumber.id != number.id
        )
    )
    if taken:
        raise ConflictException("Nomor ini sudah terverifikasi atas nama anggota lain.")
    number.status = "verified"
    number.verified_at = utcnow()
    number.code_hash = None
    number.code_expires_at = None
