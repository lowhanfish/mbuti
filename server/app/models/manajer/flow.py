from sqlalchemy import Boolean, Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.base import Base
from app.models.base import created_at, uuid_pk


class ManagerFlow(Base):
    """
    Alur satu jenis pekerjaan, milik manajer (PLANNING 0.23l). Relasinya (`agent_relations.flow_id`)
    hanya berlaku untuk tugas yang memakai alur ini.
    """

    __tablename__ = "manager_flows"

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(80), nullable=False)
    description = Column(String(300), nullable=False, default="")
    # [{agent_id, action}] berurutan; action: work atau review
    steps = Column(JSONB, nullable=False)
    # Hasil akhirnya menunggu persetujuan peminta
    final_approval = Column(Boolean, nullable=False, default=True)
    created_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    # Digantikan alur lain dengan nama yang sama; relasinya tetap untuk tugas yang berjalan
    deleted_at = Column(DateTime(timezone=True), nullable=True)
    created_at = created_at()
