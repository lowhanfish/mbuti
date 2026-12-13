"""Percakapan dengan manajer (PLANNING 0.23l)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "c8f2a4b0d175"
down_revision = "b7e1f3a9c064"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "manager_messages",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("member_id", sa.UUID(), nullable=False),
        sa.Column("direction", sa.String(length=3), nullable=False),
        sa.Column("body", sa.String(length=4000), nullable=False),
        sa.Column("proposal", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(
            "direction IN ('in', 'out')", name=op.f("ck_manager_messages_direction")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_manager_messages_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["member_id"],
            ["memberships.id"],
            name=op.f("fk_manager_messages_member_id_memberships"),
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_manager_messages")),
    )
    op.create_index(
        "ix_manager_messages_organization_id", "manager_messages", ["organization_id"]
    )
    op.create_index(
        "ix_manager_messages_member_created", "manager_messages", ["member_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_table("manager_messages")
