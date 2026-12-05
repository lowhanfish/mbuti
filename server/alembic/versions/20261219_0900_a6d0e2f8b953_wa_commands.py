"""Perintah lewat WhatsApp: tugas, cara kerja, atau sambungan (PLANNING 0.17 butir 1)

Revision ID: a6d0e2f8b953
Revises: f5c9d1e7a842
Create Date: 2026-12-05 18:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "a6d0e2f8b953"
down_revision: str | None = "f5c9d1e7a842"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")


def upgrade() -> None:
    op.create_table(
        "wa_commands",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("member_id", sa.UUID(), nullable=False),
        sa.Column("number_id", sa.UUID(), nullable=True),
        sa.Column("agent_id", sa.UUID(), nullable=False),
        sa.Column("kind", sa.String(length=8), nullable=False),
        sa.Column("status", sa.String(length=10), nullable=False),
        sa.Column("title", sa.String(length=150), nullable=False),
        sa.Column("brief", sa.String(length=4000), nullable=False),
        sa.Column("app_name", sa.String(length=80), nullable=False),
        sa.Column("task_id", sa.UUID(), nullable=True),
        sa.Column("proposal_id", sa.UUID(), nullable=True),
        sa.Column("message", sa.String(length=300), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('task', 'skill', 'connect')", name=op.f("ck_wa_commands_kind")
        ),
        sa.CheckConstraint(
            "status IN ('pending', 'done', 'cancelled', 'failed')",
            name=op.f("ck_wa_commands_status"),
        ),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["member_id"], ["memberships.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["number_id"], ["wa_numbers.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["proposal_id"], ["skill_proposals.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_wa_commands")),
    )
    op.create_index(op.f("ix_wa_commands_organization_id"), "wa_commands", ["organization_id"])
    op.create_index(op.f("ix_wa_commands_task_id"), "wa_commands", ["task_id"])
    op.create_index("ix_wa_commands_member_status", "wa_commands", ["member_id", "status"])


def downgrade() -> None:
    op.drop_index("ix_wa_commands_member_status", table_name="wa_commands")
    op.drop_index(op.f("ix_wa_commands_task_id"), table_name="wa_commands")
    op.drop_index(op.f("ix_wa_commands_organization_id"), table_name="wa_commands")
    op.drop_table("wa_commands")
