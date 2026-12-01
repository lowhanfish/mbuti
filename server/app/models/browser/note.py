from sqlalchemy import CheckConstraint, Column, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import Base
from app.models.base import created_at, updated_at, uuid_pk

NOTE_KINDS = ("how", "button")


class AppNote(Base):
    """Cara memakai aplikasi yang diingat role dari jawaban pemiliknya (E4e)."""

    __tablename__ = "app_notes"
    __table_args__ = (CheckConstraint(f"kind IN {NOTE_KINDS}", name="kind"),)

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
        UUID(as_uuid=True),
        ForeignKey("vault_accounts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kind = Column(String(8), nullable=False)
    text = Column(String(1000), nullable=False)
    # Hanya `button`: sidik tombol dan fungsinya (search, change, atau skip)
    button_key = Column(String(64), nullable=True)
    verdict = Column(String(8), nullable=True)
    answered_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    created_at = created_at()
    updated_at = updated_at()
