"""Jalan pintas dan kerja langsung pada tugas rutin (E4g)

Revision ID: a9c5e3f7d142
Revises: f8b4d2e6c031
Create Date: 2026-12-13 09:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "a9c5e3f7d142"
down_revision: str | None = "f8b4d2e6c031"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LINKS = (
    ("organization_id", "organizations"),
    ("agent_id", "agents"),
    ("account_id", "vault_accounts"),
)


def upgrade() -> None:
    op.add_column(
        "schedules", sa.Column("app", postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )
    op.create_table(
        "app_paths",
        sa.Column("id", sa.UUID(), nullable=False),
        *[sa.Column(name, sa.UUID(), nullable=False) for name, _ in LINKS],
        sa.Column("command_key", sa.String(64), nullable=False),
        sa.Column("command", sa.String(4500), nullable=False),
        sa.Column("steps", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("successful_runs", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        *[
            sa.ForeignKeyConstraint(
                [name],
                [f"{target}.id"],
                name=op.f(f"fk_app_paths_{name}_{target}"),
                ondelete="CASCADE",
            )
            for name, target in LINKS
        ],
        sa.PrimaryKeyConstraint("id", name=op.f("pk_app_paths")),
        sa.UniqueConstraint("account_id", "command_key", name=op.f("uq_app_paths_account_id")),
    )
    for column in ("organization_id", "agent_id"):
        op.create_index(op.f(f"ix_app_paths_{column}"), "app_paths", [column])


def downgrade() -> None:
    op.drop_table("app_paths")
    op.drop_column("schedules", "app")
