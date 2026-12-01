from sqlalchemy import CheckConstraint, Column, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import Base
from app.models.base import created_at, uuid_pk

FILE_SOURCES = ("download", "new_tab", "print")
FILE_CHECKS = ("matched", "mismatch", "unchecked")


class AppFile(Base):
    """Berkas yang diterima dari aplikasi selama kerja langsung (E4f)."""

    __tablename__ = "app_files"
    __table_args__ = (
        CheckConstraint(f"source IN {FILE_SOURCES}", name="source"),
        CheckConstraint(f"check_status IN {FILE_CHECKS}", name="check_status"),
    )

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("browser_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(200), nullable=False)
    mime_type = Column(String(100), nullable=False)
    size_bytes = Column(Integer, nullable=False)
    # Alamat di bawah folder unggahan
    path = Column(String(500), nullable=False)
    source = Column(String(8), nullable=False)
    check_status = Column(String(10), nullable=False, default="unchecked")
    check_detail = Column(String(500), nullable=False, default="")
    created_at = created_at()
