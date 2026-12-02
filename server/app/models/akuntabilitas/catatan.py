"""Catatan akuntabilitas sendiri: persetujuan, unduhan, dan peringatan tanggung jawab."""

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.base import Base
from app.models.base import created_at, uuid_pk


class ApprovalRecord(Base):
    """
    Siapa memutuskan apa, untuk versi berapa, kapan, dengan pesan apa, dan apa yang ditampilkan
    kepadanya. Berdiri sendiri: tidak bergantung pada riwayat WhatsApp.
    """

    __tablename__ = "approval_records"

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    approval_id = Column(
        UUID(as_uuid=True),
        ForeignKey("approvals.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    # Nama dan nomor disalin agar catatan tetap terbaca bila anggota atau nomor dihapus
    member_name = Column(String(120), nullable=False, default="")
    phone = Column(String(20), nullable=True)
    decision = Column(String(10), nullable=False)
    code = Column(String(12), nullable=True)
    version = Column(Integer, nullable=False, default=1)
    # whatsapp, web, atau delegasi
    channel = Column(String(10), nullable=False)
    message = Column(Text, nullable=False, default="")
    shown = Column(JSONB, nullable=False, default=dict)
    decided_at = Column(DateTime(timezone=True), nullable=False)
    created_at = created_at()


class DownloadLog(Base):
    """Siapa mengunduh apa dan kapan, untuk menelusuri bila data bocor."""

    __tablename__ = "download_logs"

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    member_name = Column(String(120), nullable=False, default="")
    # hasil, pengetahuan, atau aplikasi
    kind = Column(String(12), nullable=False)
    object_id = Column(String(60), nullable=False)
    file_name = Column(String(200), nullable=False)
    task_id = Column(UUID(as_uuid=True), nullable=True)
    created_at = created_at()


class ResponsibilityAck(Base):
    """Pemilik sudah membaca peringatan tanggung jawab sebuah role."""

    __tablename__ = "responsibility_acks"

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
    member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="CASCADE"), nullable=False
    )
    # Versi teks peringatan yang dibaca; naik bila teksnya berubah
    text_version = Column(Integer, nullable=False)
    accepted_at = created_at()
