"""Jalan pintas: dicari sebelum kerja langsung, disimpan sesudah berhasil (E4g)."""

import hashlib

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AppPath, BrowserRun
from app.models.base import utcnow

SAVED = "Jalan pintas disimpan untuk perintah ini."
UPDATED = "Layar atau langkahnya berbeda: jalan pintas diperbarui."
MAX_PER_ACCOUNT = 50


def command_key(command: str) -> str:
    return hashlib.sha256(" ".join(command.casefold().split()).encode()).hexdigest()


async def find(session: AsyncSession, run: BrowserRun) -> AppPath | None:
    """Hanya untuk perintah tanpa bahan dari role lain atau catatan perbaikan."""
    if run.inputs.get("bahan"):
        return None
    return await session.scalar(
        select(AppPath).where(
            AppPath.account_id == run.account_id,
            AppPath.command_key == command_key(run.inputs.get("perintah", "")),
        )
    )


def _shape(steps: list[dict]) -> list[tuple]:
    return [(s["action"], s["target"]["selector"], s["target"]["name"], s["text"]) for s in steps]


async def save(session: AsyncSession, run: BrowserRun, steps: list[dict]) -> str | None:
    """Keterangan untuk linimasa bila jalannya baru atau berubah."""
    if run.inputs.get("bahan") or run.account_id is None:
        return None
    command = run.inputs.get("perintah", "")
    found = await find(session, run)
    if found is not None:
        changed = _shape(found.steps) != _shape(steps)
        found.steps, found.updated_at = steps, utcnow()
        found.successful_runs += 1
        return UPDATED if changed else None
    old = list(
        await session.scalars(
            select(AppPath).where(AppPath.account_id == run.account_id).order_by(AppPath.updated_at)
        )
    )
    if len(old) >= MAX_PER_ACCOUNT:
        await session.delete(old[0])
    session.add(
        AppPath(
            organization_id=run.organization_id,
            agent_id=run.agent_id,
            account_id=run.account_id,
            command_key=command_key(command),
            command=command[:4500],
            steps=steps,
        )
    )
    return SAVED
