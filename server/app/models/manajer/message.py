from sqlalchemy import CheckConstraint, Column, ForeignKey, Index, String
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.base import Base
from app.models.base import created_at, uuid_pk

DIRECTIONS = ("in", "out")


class ManagerMessage(Base):
    """Percakapan seorang anggota dengan manajer: `in` dari anggota, `out` dari manajer."""

    __tablename__ = "manager_messages"
    __table_args__ = (
        CheckConstraint(f"direction IN {DIRECTIONS}", name="direction"),
        Index("ix_manager_messages_member_created", "member_id", "created_at"),
    )

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="CASCADE"), nullable=False
    )
    direction = Column(String(3), nullable=False)
    body = Column(String(4000), nullable=False)
    # Usulan tugas yang menunggu keputusan, beserta nasibnya (kontrak 25)
    proposal = Column(JSONB(none_as_null=True), nullable=True)
    created_at = created_at()
