"""
Kode OTP aplikasi luar lewat WhatsApp: role yang sedang masuk ke aplikasi meminta kodenya
kepada penanggung jawab, dan jawabannya masuk ke putaran yang menunggu.

Brankas akun tidak berubah. Yang lewat sini hanya kode sekali pakai yang diminta aplikasi
(SMS atau email), tidak pernah password atau kunci authenticator. Angka kode tidak disimpan
di catatan pesan.
"""

import re
import uuid

from sqlalchemy import cast, select
from sqlalchemy.dialects.postgresql import TEXT
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models import Agent, BrowserRun, Task
from app.services.browser.records import otp_context
from app.services.engine import flow
from app.services.wa import outbox, permintaan

TAG = re.compile(r"#\s*otp\s*[-_: ]?\s*(o[0-9a-f]{6})\s+(\d{4,10})\b", re.IGNORECASE)
CODE_IN_TEXT = re.compile(r"\b(O[0-9A-F]{6})\b")
DIGITS = re.compile(r"^\D*(\d{4,10})\D*$")
MASKED = "******"


def code_for(run_id: uuid.UUID) -> str:
    return "O" + run_id.hex[:6].upper()


def mask(text: str) -> str:
    """Isi pesan untuk catatan: angka kode OTP tidak disimpan."""
    if TAG.search(text):
        return TAG.sub(lambda m: f"#OTP-{m.group(1).upper()} {MASKED}", text)
    if DIGITS.match(text):
        return MASKED
    return text


async def request(session: AsyncSession, run: BrowserRun, task: Task) -> None:
    """Minta kode kepada penanggung jawab role, bila ia punya nomor terverifikasi."""
    member_id = await flow.owner_of(session, run.agent_id, task)
    if member_id is None:
        return
    number = await permintaan.number_for(session, member_id, run.agent_id)
    if number is None:
        return
    agent = await session.get(Agent, run.agent_id)
    code = code_for(run.id)
    minutes = max(1, settings.BROWSER_OTP_WAIT_SECONDS // 60)
    text = "\n".join(
        [
            f"[MBUTI] Kode OTP diperlukan {code}",
            f"Role {agent.name if agent else ''} sedang masuk ke aplikasi untuk tugas "
            f'"{task.title[:60]}" dan diminta kode verifikasi.',
            f"Balas pesan ini dengan angka kodenya, atau tulis: #OTP-{code} <angka kode>",
            f"Berlaku sekitar {minutes} menit. Jangan bagikan kode ini kepada siapa pun.",
        ]
    )
    outbox.queue(session, task.organization_id, number.phone, text)


async def waiting_run(session: AsyncSession, code: str) -> BrowserRun | None:
    return await session.scalar(
        select(BrowserRun).where(
            cast(BrowserRun.id, TEXT).like(code[1:].lower() + "%"),
            BrowserRun.status == "waiting_otp",
        )
    )


def can_answer(member, agent_owner_id: uuid.UUID | None) -> bool:
    return member.access_role in ("owner", "admin") or (
        agent_owner_id is not None and agent_owner_id == member.id
    )


def sealed(run: BrowserRun, digits: str) -> str:
    from app.core import encryption as enc  # noqa: PLC0415

    return enc.encrypt(digits, otp_context(run.id))
