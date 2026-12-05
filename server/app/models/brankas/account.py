from sqlalchemy import (
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import UUID

from app.db.base import Base
from app.models.base import created_at, created_by, updated_at, uuid_pk

# "ask": role bertanya dulu lewat persetujuan; "auto": langsung (PLANNING 0.17 butir 3)
MODES = ("ask", "auto")


class VaultAccount(Base):
    """
    Akun aplikasi luar milik satu role. Kolom `*_encrypted` hanya dibuka oleh
    `services/vault`; password dan kunci authenticator tidak pernah dikirim ke klien.
    """

    __tablename__ = "vault_accounts"
    __table_args__ = (
        UniqueConstraint("agent_id", "name"),
        CheckConstraint(f"access_mode IN {MODES}", name="access_mode"),
        CheckConstraint(f"change_mode IN {MODES}", name="change_mode"),
    )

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
    name = Column(String(80), nullable=False)
    url_encrypted = Column(Text, nullable=False)
    # Larik JSON alamat lain yang diizinkan
    other_urls_encrypted = Column(Text, nullable=False)
    username_encrypted = Column(Text, nullable=False)
    password_encrypted = Column(Text, nullable=False)
    totp_encrypted = Column(Text, nullable=True)
    # Penanggung jawab saat disimpan atau dikonfirmasi; berbeda dari milik role berarti terkunci
    responsible_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    password_changed_at = Column(DateTime(timezone=True), nullable=False)
    # Cara akses (masuk ke aplikasi) dan mengubah data (kirim, simpan, hapus)
    access_mode = Column(String(4), nullable=False, default="ask", server_default="ask")
    change_mode = Column(String(4), nullable=False, default="ask", server_default="ask")
    last_accessed_at = Column(DateTime(timezone=True), nullable=True)
    # Sesi masuk tersimpan (cookie dan penyimpanan peramban), terenkripsi
    session_encrypted = Column(Text, nullable=True)
    # Gagal masuk 2 kali: tidak dipakai sampai password diganti atau dikonfirmasi
    login_blocked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = created_at()
    updated_at = updated_at()
    created_by = created_by()


class VaultAccessLog(Base):
    """Satu kali role membuka akun brankas untuk sebuah tugas: siapa, kapan, dan atas izin apa."""

    __tablename__ = "vault_access_logs"
    __table_args__ = (
        CheckConstraint(f"mode IN {MODES}", name="mode"),
        Index("ix_vault_access_logs_account_created", "account_id", "created_at"),
    )

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    account_id = Column(
        UUID(as_uuid=True),
        ForeignKey("vault_accounts.id", ondelete="CASCADE"),
        nullable=False,
    )
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    task_id = Column(UUID(as_uuid=True), ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
    run_id = Column(
        UUID(as_uuid=True), ForeignKey("browser_runs.id", ondelete="SET NULL"), nullable=True
    )
    # Judul tugas saat diakses, tetap terbaca walau tugasnya dihapus
    task_title = Column(String(300), nullable=False, default="")
    # Pemberi tugas, dan yang mengizinkan bila caranya "tanya dulu"
    requested_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    approved_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    mode = Column(String(4), nullable=False)
    created_at = created_at()
