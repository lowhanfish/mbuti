from sqlalchemy import Column, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.base import Base
from app.models.base import created_at, updated_at, uuid_pk


class AppPath(Base):
    """Jalan pintas: tindakan kerja langsung yang berhasil untuk satu perintah (E4g)."""

    __tablename__ = "app_paths"
    __table_args__ = (UniqueConstraint("account_id", "command_key"),)

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    account_id = Column(
        UUID(as_uuid=True), ForeignKey("vault_accounts.id", ondelete="CASCADE"), nullable=False
    )
    # Sidik perintah (judul dan arahan, huruf kecil, spasi dirapikan)
    command_key = Column(String(64), nullable=False)
    command = Column(String(4500), nullable=False)
    # Bentuk langkahnya di services/browser/live.py
    steps = Column(JSONB, nullable=False)
    successful_runs = Column(Integer, nullable=False, default=1)
    created_at = created_at()
    updated_at = updated_at()
