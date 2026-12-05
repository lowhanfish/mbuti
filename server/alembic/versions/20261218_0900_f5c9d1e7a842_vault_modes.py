"""Brankas: cara akses dan mengubah data per isian, catatan akses (PLANNING 0.17 butir 3)

Revision ID: f5c9d1e7a842
Revises: e4b8c0d6f739
Create Date: 2026-12-05 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "f5c9d1e7a842"
down_revision: str | None = "e4b8c0d6f739"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")
MEMBER = ["memberships.id"]
MODES = "('ask', 'auto')"


def upgrade() -> None:
    op.add_column(
        "vault_accounts",
        sa.Column("access_mode", sa.String(length=4), server_default="ask", nullable=False),
    )
    op.add_column(
        "vault_accounts",
        sa.Column("change_mode", sa.String(length=4), server_default="ask", nullable=False),
    )
    op.create_check_constraint(
        op.f("ck_vault_accounts_access_mode"), "vault_accounts", f"access_mode IN {MODES}"
    )
    op.create_check_constraint(
        op.f("ck_vault_accounts_change_mode"), "vault_accounts", f"change_mode IN {MODES}"
    )
    # "Terakhir dipakai" (hanya saat berhasil) diganti "terakhir diakses"
    op.alter_column("vault_accounts", "last_used_at", new_column_name="last_accessed_at")

    op.create_table(
        "vault_access_logs",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("account_id", sa.UUID(), nullable=False),
        sa.Column("agent_id", sa.UUID(), nullable=False),
        sa.Column("task_id", sa.UUID(), nullable=True),
        sa.Column("run_id", sa.UUID(), nullable=True),
        sa.Column("task_title", sa.String(length=300), nullable=False),
        sa.Column("requested_by_member_id", sa.UUID(), nullable=True),
        sa.Column("approved_by_member_id", sa.UUID(), nullable=True),
        sa.Column("mode", sa.String(length=4), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.CheckConstraint(f"mode IN {MODES}", name=op.f("ck_vault_access_logs_mode")),
        sa.ForeignKeyConstraint(["organization_id"], ["organizations.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["account_id"], ["vault_accounts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["agent_id"], ["agents.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["task_id"], ["tasks.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["run_id"], ["browser_runs.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["requested_by_member_id"], MEMBER, ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["approved_by_member_id"], MEMBER, ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_vault_access_logs")),
    )
    op.create_index(
        op.f("ix_vault_access_logs_organization_id"), "vault_access_logs", ["organization_id"]
    )
    op.create_index(
        "ix_vault_access_logs_account_created", "vault_access_logs", ["account_id", "created_at"]
    )


def downgrade() -> None:
    op.drop_index("ix_vault_access_logs_account_created", table_name="vault_access_logs")
    op.drop_index(op.f("ix_vault_access_logs_organization_id"), table_name="vault_access_logs")
    op.drop_table("vault_access_logs")
    op.alter_column("vault_accounts", "last_accessed_at", new_column_name="last_used_at")
    op.drop_constraint(op.f("ck_vault_accounts_change_mode"), "vault_accounts", type_="check")
    op.drop_constraint(op.f("ck_vault_accounts_access_mode"), "vault_accounts", type_="check")
    op.drop_column("vault_accounts", "change_mode")
    op.drop_column("vault_accounts", "access_mode")
