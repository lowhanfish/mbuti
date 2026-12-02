from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.base import Base
from app.models.base import created_at, uuid_pk

RUN_STATUSES = (
    "queued",
    "running",
    "waiting_approval",
    "waiting_otp",
    # Menunggu jawaban pemilik atas pertanyaan role
    "waiting_answer",
    "succeeded",
    "failed",
    "stopped",
)
# Putaran yang belum selesai
ACTIVE_RUN_STATUSES = (
    "queued",
    "running",
    "waiting_approval",
    "waiting_otp",
    "waiting_answer",
)


def _list() -> Column:
    return Column(JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb"))


def _member() -> Column:
    return Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )


class BrowserRun(Base):
    """Satu kali bekerja di aplikasi."""

    __tablename__ = "browser_runs"
    __table_args__ = (CheckConstraint(f"status IN {RUN_STATUSES}", name="status"),)

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Role, akun brankas, tugas, dan langkah tugas yang dikerjakan
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("vault_accounts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    step_id = Column(
        UUID(as_uuid=True),
        ForeignKey("task_steps.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    status = Column(String(20), nullable=False, default="queued")
    message = Column(String(500), nullable=False, default="")
    # {perintah, bahan}: perintah dari tugas, bahan dari langkah lain
    inputs = Column(JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb"))
    # [{label, value}] yang dibaca dari halaman
    outputs = _list()
    # Pertanyaan yang sedang menunggu manusia (persetujuan, OTP, atau jawaban)
    pending = Column(JSONB, nullable=True)
    # Bekal untuk melanjutkan sesudah menunggu manusia (services/browser/live.py)
    memory = Column(JSONB(none_as_null=True), nullable=True)
    approved_by_member_id = _member()
    # Kode OTP titipan pemilik; terenkripsi dan dihapus begitu dipakai
    otp_encrypted = Column(Text, nullable=True)
    # Diisi tepat sebelum tombol berisiko ditekan: putaran ini tidak boleh diulang otomatis
    submitted_at = Column(DateTime(timezone=True), nullable=True)
    created_by_member_id = _member()
    created_at = created_at()
    started_at = Column(DateTime(timezone=True), nullable=True)
    finished_at = Column(DateTime(timezone=True), nullable=True)
    # Tanda hidup dari worker
    claimed_at = Column(DateTime(timezone=True), nullable=True)


Index("ix_browser_runs_status", BrowserRun.status)


class BrowserRunEvent(Base):
    """Catatan putaran beserta bukti tangkapan layarnya."""

    __tablename__ = "browser_run_events"
    __table_args__ = (UniqueConstraint("run_id", "no"),)

    id = uuid_pk()
    run_id = Column(
        UUID(as_uuid=True),
        ForeignKey("browser_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    no = Column(Integer, nullable=False)
    step_no = Column(Integer, nullable=True)
    message = Column(String(500), nullable=False)
    # done, waiting, blocked, failed
    status = Column(String(8), nullable=False)
    has_screenshot = Column(Boolean, nullable=False, default=False)
    created_at = created_at()
