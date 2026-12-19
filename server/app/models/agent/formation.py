"""Pembentukan role (fase E1a): revisi, keterampilan, tanya jawab, dan permintaan alat."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from app.db.base import Base
from app.models.base import created_at, created_by, updated_at, uuid_pk

PROPOSAL_STATUSES = ("drafting", "ready", "approved", "rejected", "failed")

REVISION_STATUSES = (
    "draft",
    "analyzing",
    "questioning",
    "ready",
    "final",
    "superseded",
    "discarded",
)
OPEN_REVISION_STATUSES = ("draft", "analyzing", "questioning", "ready")
REVISION_SOURCES = ("formation", "manual", "restore")
TOOL_SUPPORTS = ("supported", "upcoming", "substitute", "unsupported")


class AgentRevision(Base):
    """
    Satu versi role. Kartu (`card`: ringkasan, tujuan, temuan) dan isian kerja (`snapshot`)
    disimpan per revisi; keterampilannya di `agent_skills`. Final menyalin `snapshot` ke `agents`.
    """

    __tablename__ = "agent_revisions"
    __table_args__ = (
        UniqueConstraint("agent_id", "version_no", name="uq_agent_revisions_number"),
        CheckConstraint(f"status IN {REVISION_STATUSES}", name="status"),
        CheckConstraint(f"source IN {REVISION_SOURCES}", name="source"),
        CheckConstraint("job IS NULL OR job IN ('analysis', 'round')", name="job"),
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
    version_no = Column(Integer, nullable=False)
    status = Column(String(12), nullable=False)
    source = Column(String(10), nullable=False)
    # description, tools, represented, owner_member_id
    materials = Column(JSONB, nullable=False, default=dict)
    # summary, goal, findings; kosong sebelum analisis
    card = Column(JSONB, nullable=True)
    snapshot = Column(JSONB, nullable=False)
    round_no = Column(Integer, nullable=False, default=0)
    # Bagian kartu yang berubah pada putaran terakhir
    changed = Column(JSONB, nullable=False, default=list)
    agent_satisfied = Column(Boolean, nullable=False, default=False)
    change_note = Column(String(1000), nullable=False, default="")
    # Pekerjaan latar yang sedang berjalan: analysis atau round
    job = Column(String(10), nullable=True)
    # Putaran ini diminta berakhir ("Cukup, ke Final")
    job_finish = Column(Boolean, nullable=False, default=False)
    job_started_at = Column(DateTime(timezone=True), nullable=True)
    error_message = Column(String(300), nullable=True)
    finalized_at = Column(DateTime(timezone=True), nullable=True)
    finalized_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    created_at = created_at()
    updated_at = updated_at()
    created_by = created_by()


# Paling banyak satu revisi terbuka per role
Index(
    "uq_agent_revisions_open",
    AgentRevision.agent_id,
    unique=True,
    postgresql_where=text(f"status IN {OPEN_REVISION_STATUSES}"),
)


class AgentSkill(Base):
    """Satu keterampilan pada kartu sebuah revisi."""

    __tablename__ = "agent_skills"
    __table_args__ = (
        UniqueConstraint("revision_id", "key", name="uq_agent_skills_key"),
        CheckConstraint(f"support IN {TOOL_SUPPORTS}", name="support"),
        CheckConstraint("origin IN ('formation', 'learned')", name="origin"),
    )

    id = uuid_pk()
    revision_id = Column(
        UUID(as_uuid=True),
        ForeignKey("agent_revisions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    key = Column(String(40), nullable=False)
    name = Column(String(120), nullable=False)
    description = Column(String(600), nullable=False, default="")
    # [{text, approval}]
    steps = Column(JSONB, nullable=False, default=list)
    inputs = Column(JSONB, nullable=False, default=list)
    outputs = Column(JSONB, nullable=False, default=list)
    # [{key, requested, name, support, note}]
    tools = Column(JSONB, nullable=False, default=list)
    support = Column(String(12), nullable=False, default="supported")
    substitute_note = Column(String(400), nullable=False, default="")
    sort_order = Column(Integer, nullable=False, default=0)
    # formation: dari pembentukan role; learned: cara kerja baru yang disepakati (PLANNING 0.17)
    origin = Column(String(12), nullable=False, default="formation", server_default="formation")
    # Untuk learned: [{title, url, domain, retrieved_at}] dan kode usulannya
    sources = Column(JSONB, nullable=False, default=list, server_default="[]")
    proposal_code = Column(String(12), nullable=True)


class AgentFormationMessage(Base):
    """Pertanyaan, jawaban, keberatan, dan catatan dalam tanya jawab pembentukan."""

    __tablename__ = "agent_formation_messages"
    __table_args__ = (
        CheckConstraint("author IN ('agent', 'member')", name="author"),
        CheckConstraint("kind IN ('question', 'answer', 'objection', 'note')", name="kind"),
    )

    id = uuid_pk()
    revision_id = Column(
        UUID(as_uuid=True),
        ForeignKey("agent_revisions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    round_no = Column(Integer, nullable=False)
    author = Column(String(10), nullable=False)
    kind = Column(String(10), nullable=False)
    # Untuk jawaban: pertanyaan yang dijawab
    question_id = Column(UUID(as_uuid=True), nullable=True)
    required = Column(Boolean, nullable=False, default=False)
    text = Column(Text, nullable=False)
    skipped = Column(Boolean, nullable=False, default=False)
    # Rujukan ke uraian jabatan, mis. ["Uraian jabatan, hlm. 2"]
    refs = Column(JSONB, nullable=False, default=list)
    author_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    created_at = created_at()


class ToolRequest(Base):
    """Alat yang disebut pembuat role tetapi belum ada di katalog; dibaca pengelola platform."""

    __tablename__ = "tool_requests"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'planned', 'done', 'declined')", name="status"),
    )

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False
    )
    revision_id = Column(
        UUID(as_uuid=True), ForeignKey("agent_revisions.id", ondelete="SET NULL"), nullable=True
    )
    skill_name = Column(String(120), nullable=False)
    requested = Column(String(80), nullable=False)
    status = Column(String(10), nullable=False, default="open")
    created_at = created_at()


class UploadedSkill(Base):
    """
    Skill berupa berkas `.md` yang diunggah manusia (PLANNING 0.19). Dibaca tanpa dijalankan,
    ditinjau dulu, dan setelah aktif dibaca utuh saat bekerja. Bukan izin.

    Skill role punya `agent_id`. Skill organisasi punya `app_origin`, dan dipakai semua role
    yang punya akun aplikasi itu.
    """

    __tablename__ = "uploaded_skills"
    __table_args__ = (
        CheckConstraint("status IN ('draft', 'active')", name="status"),
        CheckConstraint("(agent_id IS NULL) <> (app_origin IS NULL)", name="scope"),
    )

    id = uuid_pk()
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=True, index=True
    )
    # `skema://host[:port]` aplikasi, untuk skill organisasi
    app_origin = Column(String(300), nullable=True)
    name = Column(String(120), nullable=False)
    description = Column(String(600), nullable=False, default="")
    body = Column(Text, nullable=False)
    filename = Column(String(160), nullable=False, default="")
    version = Column(String(40), nullable=False, default="")
    license = Column(String(120), nullable=False, default="")
    # Kalimat yang perlu diperiksa sebelum disetujui: [{text, why}]
    flags = Column(JSONB, nullable=False, default=list)
    status = Column(String(10), nullable=False, default="draft")
    uploaded_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    approved_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    approved_at = Column(DateTime(timezone=True), nullable=True)
    created_at = created_at()


class SkillProposal(Base):
    """
    Usulan cara kerja baru untuk sebuah role (PLANNING 0.17): disusun AI dari alat yang ada, dan
    bila perlu dari internet, lalu disimpan hanya bila disepakati pengguna role. Kodenya C001,
    C002, dan seterusnya, dan bisa diputuskan lewat WhatsApp seperti persetujuan pekerjaan.
    """

    __tablename__ = "skill_proposals"
    __table_args__ = (CheckConstraint(f"status IN {PROPOSAL_STATUSES}", name="status"),)

    id = uuid_pk()
    seq = Column(Integer, Identity(), nullable=False)
    organization_id = Column(
        UUID(as_uuid=True),
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    agent_id = Column(
        UUID(as_uuid=True), ForeignKey("agents.id", ondelete="CASCADE"), nullable=False, index=True
    )
    requested_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    # Nomor WhatsApp tempat usulan dibicarakan; kosong bila dari aplikasi
    number_id = Column(
        UUID(as_uuid=True), ForeignKey("wa_numbers.id", ondelete="SET NULL"), nullable=True
    )
    topic = Column(String(500), nullable=False)
    status = Column(String(10), nullable=False, default="drafting", index=True)
    # Putaran penyusunan; naik setiap diminta perbaikan
    round_no = Column(Integer, nullable=False, default=1)
    # Catatan perbaikan dari pengguna untuk putaran berikutnya
    note = Column(String(1000), nullable=False, default="")
    name = Column(String(120), nullable=False, default="")
    description = Column(String(600), nullable=False, default="")
    # [{text, approval}]
    steps = Column(JSONB, nullable=False, default=list)
    # [{key, requested, name, support, note}], hanya dari katalog
    tools = Column(JSONB, nullable=False, default=list)
    # [{no, title, url, domain, snippet, retrieved_at}]
    sources = Column(JSONB, nullable=False, default=list)
    # Kalimat yang tampak seperti perintah tersembunyi atau program: [{text, why}]
    flags = Column(JSONB, nullable=False, default=list)
    from_internet = Column(Boolean, nullable=False, default=False)
    error_message = Column(String(300), nullable=True)
    decided_by_member_id = Column(
        UUID(as_uuid=True), ForeignKey("memberships.id", ondelete="SET NULL"), nullable=True
    )
    decided_at = Column(DateTime(timezone=True), nullable=True)
    # Versi role tempat keterampilan ini disimpan
    revision_id = Column(
        UUID(as_uuid=True), ForeignKey("agent_revisions.id", ondelete="SET NULL"), nullable=True
    )
    created_at = created_at()
    updated_at = updated_at()

    @property
    def code(self) -> str:
        return f"C{self.seq:03d}"
