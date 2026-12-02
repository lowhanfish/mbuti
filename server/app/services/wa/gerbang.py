"""Aturan WhatsApp per role: nomor pilihan dan gerbang pemilik."""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import WaRoleSetting


async def owner_gate(session: AsyncSession, agent_id: uuid.UUID) -> bool:
    gate = await session.scalar(
        select(WaRoleSetting.owner_gate).where(WaRoleSetting.agent_id == agent_id)
    )
    return bool(gate)
