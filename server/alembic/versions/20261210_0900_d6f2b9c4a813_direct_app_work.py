"""Kerja langsung di aplikasi (E4d)

Revision ID: d6f2b9c4a813
Revises: c5e1a8d3f642
Create Date: 2026-12-10 09:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "d6f2b9c4a813"
down_revision: str | None = "c5e1a8d3f642"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LINKS = (
    ("agent_id", "agents", "CASCADE"),
    ("account_id", "vault_accounts", "SET NULL"),
    ("step_id", "task_steps", "CASCADE"),
)
MODE = "ck_browser_runs_mode"


def _mode_check(modes: tuple[str, ...]) -> None:
    op.drop_constraint(op.f(MODE), "browser_runs", type_="check")
    op.create_check_constraint(op.f(MODE), "browser_runs", f"mode IN {modes}")


def upgrade() -> None:
    op.add_column("tasks", sa.Column("app", postgresql.JSONB(astext_type=sa.Text()), nullable=True))
    op.alter_column("browser_runs", "flow_id", existing_type=sa.UUID(), nullable=True)
    for column, target, ondelete in LINKS:
        op.add_column("browser_runs", sa.Column(column, sa.UUID(), nullable=True))
        op.create_foreign_key(
            op.f(f"fk_browser_runs_{column}_{target}"),
            "browser_runs",
            target,
            [column],
            ["id"],
            ondelete=ondelete,
        )
        op.create_index(op.f(f"ix_browser_runs_{column}"), "browser_runs", [column])
    _mode_check(("learn", "replay", "repair", "live"))


def downgrade() -> None:
    op.execute("DELETE FROM browser_runs WHERE flow_id IS NULL")
    _mode_check(("learn", "replay", "repair"))
    for column, target, _ in reversed(LINKS):
        op.drop_index(op.f(f"ix_browser_runs_{column}"), table_name="browser_runs")
        op.drop_constraint(
            op.f(f"fk_browser_runs_{column}_{target}"), "browser_runs", type_="foreignkey"
        )
        op.drop_column("browser_runs", column)
    op.alter_column("browser_runs", "flow_id", existing_type=sa.UUID(), nullable=False)
    op.drop_column("tasks", "app")
