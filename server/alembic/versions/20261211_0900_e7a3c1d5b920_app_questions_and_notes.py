"""Bertanya saat ragu, persetujuan di tengah jalan, dan catatan aplikasi (E4e)

Revision ID: e7a3c1d5b920
Revises: d6f2b9c4a813
Create Date: 2026-12-11 09:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "e7a3c1d5b920"
down_revision: str | None = "d6f2b9c4a813"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STATUS = "ck_browser_runs_status"
BEFORE = (
    "queued",
    "running",
    "waiting_approval",
    "waiting_otp",
    "succeeded",
    "failed",
    "stopped",
    "needs_repair",
)
AFTER = (*BEFORE[:4], "waiting_answer", *BEFORE[4:])
LINKS = (
    ("organization_id", "organizations", "CASCADE", False),
    ("agent_id", "agents", "CASCADE", False),
    ("account_id", "vault_accounts", "CASCADE", False),
    ("answered_by_member_id", "memberships", "SET NULL", True),
)


def _status_check(statuses: tuple[str, ...]) -> None:
    op.drop_constraint(op.f(STATUS), "browser_runs", type_="check")
    op.create_check_constraint(op.f(STATUS), "browser_runs", f"status IN {statuses}")


def upgrade() -> None:
    op.add_column(
        "browser_runs",
        sa.Column("memory", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    _status_check(AFTER)
    op.create_table(
        "app_notes",
        sa.Column("id", sa.UUID(), nullable=False),
        *[sa.Column(name, sa.UUID(), nullable=empty) for name, _, _, empty in LINKS],
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("text", sa.String(1000), nullable=False),
        sa.Column("button_key", sa.String(64), nullable=True),
        sa.Column("verdict", sa.String(8), nullable=True),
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
        sa.CheckConstraint("kind IN ('how', 'button')", name=op.f("ck_app_notes_kind")),
        *[
            sa.ForeignKeyConstraint(
                [name],
                [f"{target}.id"],
                name=op.f(f"fk_app_notes_{name}_{target}"),
                ondelete=ondelete,
            )
            for name, target, ondelete, _ in LINKS
        ],
        sa.PrimaryKeyConstraint("id", name=op.f("pk_app_notes")),
    )
    for column in ("organization_id", "agent_id", "account_id"):
        op.create_index(op.f(f"ix_app_notes_{column}"), "app_notes", [column])


def downgrade() -> None:
    op.drop_table("app_notes")
    op.execute("UPDATE browser_runs SET status = 'stopped' WHERE status = 'waiting_answer'")
    _status_check(BEFORE)
    op.drop_column("browser_runs", "memory")
