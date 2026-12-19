"""Skill unggahan untuk role (PLANNING 0.19)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "a7d3e9f1b524"
down_revision = "f2c5d8e0a413"
branch_labels = None
depends_on = None

UUID = postgresql.UUID(as_uuid=True)


def _member(name: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        [name],
        ["memberships.id"],
        name=f"fk_uploaded_skills_{name}_memberships",
        ondelete="SET NULL",
    )


def upgrade() -> None:
    op.create_table(
        "uploaded_skills",
        sa.Column("id", UUID, nullable=False),
        sa.Column("organization_id", UUID, nullable=False),
        sa.Column("agent_id", UUID, nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("description", sa.String(600), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("filename", sa.String(160), nullable=False),
        sa.Column("version", sa.String(40), nullable=False),
        sa.Column("license", sa.String(120), nullable=False),
        sa.Column("flags", postgresql.JSONB(), nullable=False),
        sa.Column("status", sa.String(10), nullable=False),
        sa.Column("uploaded_by_member_id", UUID, nullable=True),
        sa.Column("approved_by_member_id", UUID, nullable=True),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint("status IN ('draft', 'active')", name="ck_uploaded_skills_status"),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name="fk_uploaded_skills_organization_id_organizations",
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name="fk_uploaded_skills_agent_id_agents",
            ondelete="CASCADE",
        ),
        _member("uploaded_by_member_id"),
        _member("approved_by_member_id"),
        sa.PrimaryKeyConstraint("id", name="pk_uploaded_skills"),
    )
    op.create_index("ix_uploaded_skills_organization_id", "uploaded_skills", ["organization_id"])
    op.create_index("ix_uploaded_skills_agent_id", "uploaded_skills", ["agent_id"])


def downgrade() -> None:
    op.drop_table("uploaded_skills")
