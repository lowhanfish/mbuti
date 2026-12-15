"""Akun brankas yang boleh dipakai program, beserta sesi tersimpannya."""

import json
import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Agent, BrowserRun, Membership, Task, VaultAccessLog, VaultAccount
from app.models.base import utcnow
from app.services.vault import secrets
from app.services.vault.addresses import origin_of

DELETED = "Akun brankas yang dipilih sudah dihapus."
LOCKED = "Akun brankas perlu dikonfirmasi penanggung jawab di tab Brankas."
BLOCKED = (
    "Akun brankas ini gagal masuk sebelumnya. Ganti passwordnya atau konfirmasi di tab Brankas."
)


# Kunci di `BrowserRun.inputs`: anggota yang mengizinkan akses untuk putaran ini
ACCESS_OK = "izin_akses"
# Rencana kerja yang disusun sebelum masuk, ditampilkan bersama permintaan izin
PLAN = "rencana"
# Perintahnya hanya meminta dibaca: izin akses tidak ikut mengizinkan menyimpan
READ_ONLY = "hanya_baca"


def needs_access(account: VaultAccount, run: BrowserRun) -> bool:
    """Cara akses "tanya dulu" dan putaran ini belum diizinkan."""
    return account.access_mode != "auto" and not (run.inputs or {}).get(ACCESS_OK)


def ask_access(run: BrowserRun, account: VaultAccount, task: Task, routine: bool = False) -> str:
    """Putaran menunggu izin akses; satu kali izin berlaku untuk seluruh putaran."""
    plan = ((run.inputs or {}).get(PLAN) or "").strip()
    question = (
        f'Boleh saya akses {account.name} untuk mengerjakan tugas "{task.title}"? '
        + (f"Rencana saya:\n{plan}\n" if plan else "")
        + (
            "Saya hanya membaca. Kalau ternyata ada yang perlu disimpan, saya tanya dulu."
            if (run.inputs or {}).get(READ_ONLY)
            else "Sesudah diizinkan, saya masuk sendiri dan menyimpan isian untuk tugas ini "
            "tanpa bertanya lagi. Menghapus tetap saya tanyakan."
        )
        + (
            " Ini tugas rutin: izin dari penanggung jawab akun berlaku juga untuk putaran "
            "berikutnya."
            if routine
            else ""
        )
        + (" Balas ya, atau tulis koreksi Anda." if plan else "")
    )
    run.status = "waiting_approval"
    run.pending = {"kind": "access", "question": question, "values": [], "choices": []}
    run.message = "Menunggu izin akses."
    run.claimed_at = None
    return question


def allow_access(run: BrowserRun, member_id: uuid.UUID) -> None:
    run.inputs = {**(run.inputs or {}), ACCESS_OK: str(member_id)}


async def record_access(
    session: AsyncSession, run: BrowserRun, account: VaultAccount, task: Task
) -> None:
    """Dicatat sekali per putaran, saat program pertama kali membuka akunnya."""
    seen = await session.scalar(
        select(VaultAccessLog.id).where(VaultAccessLog.run_id == run.id).limit(1)
    )
    if seen:
        return
    allowed = (run.inputs or {}).get(ACCESS_OK)
    session.add(
        VaultAccessLog(
            organization_id=run.organization_id,
            account_id=account.id,
            agent_id=run.agent_id,
            task_id=run.task_id,
            run_id=run.id,
            task_title=(task.title or "")[:300],
            requested_by_member_id=run.created_by_member_id,
            approved_by_member_id=uuid.UUID(allowed) if allowed else None,
            mode="ask" if allowed else "auto",
        )
    )
    account.last_accessed_at = utcnow()


def is_locked(account: VaultAccount, responsible: Membership | None) -> bool:
    """Tidak dipakai sampai penanggung jawab yang sekarang menyimpan atau mengonfirmasinya."""
    return (
        responsible is None
        or responsible.status != "active"
        or account.responsible_member_id != responsible.id
    )


def problem(
    account: VaultAccount | None, agent: Agent, responsible: Membership | None
) -> str | None:
    """Alasan akun tidak boleh dipakai sekarang, atau None."""
    if account is None or account.agent_id != agent.id:
        return DELETED
    if is_locked(account, responsible):
        return LOCKED
    if account.login_blocked_at is not None:
        return BLOCKED
    return None


def credentials(account: VaultAccount) -> secrets.Credentials:
    url = secrets.open_text(account, "url")
    origins = frozenset(origin_of(u) for u in [url, *secrets.other_urls(account)])
    return secrets.Credentials(
        url=url,
        origins=origins,
        username=secrets.open_text(account, "username"),
        password=secrets.open_text(account, "password"),
        totp=secrets.totp_key(account),
    )


def stored_session(account: VaultAccount) -> dict | None:
    if account.session_encrypted is None:
        return None
    return json.loads(secrets.open_text(account, "session"))


def keep_session(account: VaultAccount, state: dict | None) -> None:
    if state is None:
        account.session_encrypted = None
    else:
        secrets.seal(account, "session", json.dumps(state))
