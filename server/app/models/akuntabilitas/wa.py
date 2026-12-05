"""Nomor WhatsApp, permintaan persetujuan, dan pesan (persetujuan lewat WhatsApp)."""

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
from app.models.base import created_at, updated_at, uuid_pk

REQUEST_STATUSES = ("open", "decided", "superseded", "cancelled")
# Perintah lewat WhatsApp (PLANNING 0.17 butir 1)
COMMAND_KINDS = ("task", "skill", "connect")
COMMAND_STATUSES = ("pending", "done", "cancelled", "failed")


class WaNumber(Base):
    """Nomor milik satu anggota. Hanya nomor terverifikasi yang pesannya sah."""

    __tablename__ = "wa_numbers"
    __table_args__ = (
        CheckConstraint("status IN ('pending', 'verified')", name="status"),
        # Satu nomor terverifikasi hanya milik satu anggota, agar pengirim tidak ambigu
        Index(
            "uq_wa_numbers_verified_phone",
            "phone",
            unique=True,
            postgresql_where=text("status = 'verified'"),
        ),
    )

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    member_id = Column(
        UUID(as_uuid=True),
        ForeignKey("memberships.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Angka saja dengan kode negara, mis. 6281234567890
    phone = Column(String(20), nullable=False, index=True)
    label = Column(String(60), nullable=False, default="")
    status = Column(String(10), nullable=False, default="pending")
    code_hash = Column(String(64), nullable=True)
    code_expires_at = Column(DateTime(timezone=True), nullable=True)
    attempts = Column(Integer, nullable=False, default=0)
    verified_at = Column(DateTime(timezone=True), nullable=True)
    created_at = created_at()


class WaRoleSetting(Base):
    """Nomor dan aturan WhatsApp sebuah role."""

    __tablename__ = "wa_role_settings"

    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), primary_key=True
    )
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Kosong berarti memakai nomor terverifikasi pertama milik pemilik role
    number_id = Column(
        UUID(as_uuid=True), ForeignKey("wa_numbers.id", ondelete="SET NULL"), nullable=True
    )
    # Hasil role dilaporkan dulu ke pemilik; relasi berikutnya jalan setelah pemilik setuju
    owner_gate = Column(Boolean, nullable=False, default=False, server_default="false")
    updated_at = updated_at()


class WaRequest(Base):
    """Satu permintaan persetujuan yang dikirim ke pemilik lewat WhatsApp."""

    __tablename__ = "wa_requests"
    __table_args__ = (
        CheckConstraint(f"status IN {REQUEST_STATUSES}", name="status"),
        UniqueConstraint("code", name="uq_wa_requests_code"),
    )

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
    # Role pembuat hasil; permintaan lama pada role yang sama diganti oleh yang baru
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="SET NULL"), nullable=True
    )
    member_id = Column(
        UUID(as_uuid=True),
        ForeignKey("memberships.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    number_id = Column(
        UUID(as_uuid=True), ForeignKey("wa_numbers.id", ondelete="SET NULL"), nullable=True
    )
    code = Column(String(12), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    status = Column(String(12), nullable=False, default="open")
    # Yang ditampilkan kepada pemilik: teks pesan, tautan, ringkasan, versi
    shown = Column(JSONB, nullable=False, default=dict)
    reminders = Column(Integer, nullable=False, default=0)
    reminded_at = Column(DateTime(timezone=True), nullable=True)
    decided_at = Column(DateTime(timezone=True), nullable=True)
    created_at = created_at()


class WaMessage(Base):
    """Setiap pesan masuk dan keluar; catatan kanal, bukan catatan persetujuan."""

    __tablename__ = "wa_messages"
    __table_args__ = (CheckConstraint("direction IN ('in', 'out')", name="direction"),)

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    direction = Column(String(3), nullable=False)
    phone = Column(String(20), nullable=False, index=True)
    body = Column(Text, nullable=False)
    channel = Column(String(12), nullable=False)
    # queued, sent, failed untuk keluar; received untuk masuk
    status = Column(String(10), nullable=False, index=True)
    attempts = Column(Integer, nullable=False, default=0)
    provider_ref = Column(String(120), nullable=True, index=True)
    reply_to_ref = Column(String(120), nullable=True)
    request_id = Column(
        UUID(as_uuid=True), ForeignKey("wa_requests.id", ondelete="SET NULL"), nullable=True
    )
    # Hasil pembacaan pesan masuk: decision, delegate, view, clarify, unverified, unknown, ...
    # Pesan tentang usulan cara kerja (C001), bukan persetujuan pekerjaan
    proposal_id = Column(
        UUID(as_uuid=True),
        ForeignKey("skill_proposals.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    outcome = Column(String(20), nullable=True)
    # Berkas yang ikut dikirim (pesan keluar): {path, file_name, media}; body menjadi keterangannya
    attachment = Column(JSONB, nullable=True)
    created_at = created_at()


class WaDelegation(Base):
    """Pemilik berpesan "kerjakan semuanya, saya lihat di akhir" untuk satu tugas."""

    __tablename__ = "wa_delegations"
    __table_args__ = (UniqueConstraint("task_id", "member_id", name="uq_wa_delegations"),)

    id = uuid_pk()
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True
    )
    member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="CASCADE"), nullable=False
    )
    created_at = created_at()


class WaCommand(Base):
    """
    Permintaan baru lewat WhatsApp: tugas untuk role, cara kerja baru, atau sambungan ke aplikasi
    lain. Tugas dan cara kerja dirangkum dulu dan baru dijalankan sesudah pengirimnya membalas
    "ya"; kabar selesainya tugas dikirim ke nomor ini.
    """

    __tablename__ = "wa_commands"
    __table_args__ = (
        CheckConstraint(f"kind IN {COMMAND_KINDS}", name="kind"),
        CheckConstraint(f"status IN {COMMAND_STATUSES}", name="status"),
        Index("ix_wa_commands_member_status", "member_id", "status"),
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
    number_id = Column(
        UUID(as_uuid=True), ForeignKey("wa_numbers.id", ondelete="SET NULL"), nullable=True
    )
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    kind = Column(String(8), nullable=False)
    status = Column(String(10), nullable=False, default="pending")
    title = Column(String(150), nullable=False, default="")
    brief = Column(String(4000), nullable=False, default="")
    # Nama aplikasi untuk sambungan
    app_name = Column(String(80), nullable=False, default="")
    task_id = Column(
        UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True
    )
    proposal_id = Column(
        UUID(as_uuid=True), ForeignKey("skill_proposals.id", ondelete="SET NULL"), nullable=True
    )
    # Alasan bila gagal dijalankan, mis. isian wajib role belum ada
    message = Column(String(300), nullable=False, default="")
    created_at = created_at()
    decided_at = Column(DateTime(timezone=True), nullable=True)
