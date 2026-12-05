"""Usulan cara kerja baru (C001): disusun AI, disimpan bila disepakati (PLANNING 0.17)

Revision ID: e4b8c0d6f739
Revises: d3a7b9c5e628
Create Date: 2026-12-05 09:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "e4b8c0d6f739"
down_revision: str | None = "d3a7b9c5e628"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

JSON = postgresql.JSONB(astext_type=sa.Text())
NOW = sa.text("now()")
MEMBER = ["memberships.id"]


def upgrade() -> None:
    op.create_table(
        "skill_proposals",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("seq", sa.Integer(), sa.Identity(always=False), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("agent_id", sa.UUID(), nullable=False),
        sa.Column("requested_by_member_id", sa.UUID(), nullable=True),
        sa.Column("number_id", sa.UUID(), nullable=True),
        sa.Column("topic", sa.String(length=500), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("round_no", sa.Integer(), nullable=False),
        sa.Column("note", sa.String(length=1000), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=600), nullable=False),
        sa.Column("steps", JSON, nullable=False),
        sa.Column("tools", JSON, nullable=False),
        sa.Column("sources", JSON, nullable=False),
        sa.Column("flags", JSON, nullable=False),
        sa.Column("from_internet", sa.Boolean(), nullable=False),
        sa.Column("error_message", sa.String(length=300), nullable=True),
        sa.Column("decided_by_member_id", sa.UUID(), nullable=True),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revision_id", sa.UUID(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(
            "status IN ('drafting', 'ready', 'approved', 'rejected', 'failed')",
            name=op.f("ck_skill_proposals_status"),
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["requested_by_member_id"], MEMBER, ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["number_id"], ["wa_numbers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["decided_by_member_id"], MEMBER, ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["revision_id"], ["agent_revisions.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_skill_proposals_organization_id", "skill_proposals", ["organization_id"])
    op.create_index("ix_skill_proposals_agent_id", "skill_proposals", ["agent_id"])
    op.create_index("ix_skill_proposals_status", "skill_proposals", ["status"])
    op.add_column(
        "agent_skills",
        sa.Column("origin", sa.String(length=12), server_default="formation", nullable=False),
    )
    op.add_column("agent_skills", sa.Column("sources", JSON, server_default="[]", nullable=False))
    op.add_column("agent_skills", sa.Column("proposal_code", sa.String(length=12), nullable=True))
    op.create_check_constraint(
        op.f("ck_agent_skills_origin"), "agent_skills", "origin IN ('formation', 'learned')"
    )
    op.add_column("wa_messages", sa.Column("proposal_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_wa_messages_proposal_id_skill_proposals"),
        "wa_messages",
        "skill_proposals",
        ["proposal_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_wa_messages_proposal_id", "wa_messages", ["proposal_id"])


def downgrade() -> None:
    op.drop_index("ix_wa_messages_proposal_id", table_name="wa_messages")
    op.drop_constraint(
        "fk_wa_messages_proposal_id_skill_proposals", "wa_messages", type_="foreignkey"
    )
    op.drop_column("wa_messages", "proposal_id")
    op.drop_constraint(op.f("ck_agent_skills_origin"), "agent_skills", type_="check")
    op.drop_column("agent_skills", "proposal_code")
    op.drop_column("agent_skills", "sources")
    op.drop_column("agent_skills", "origin")
    op.drop_table("skill_proposals")
