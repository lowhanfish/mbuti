"""Berkas hasil dari aplikasi (E4f)

Revision ID: f8b4d2e6c031
Revises: e7a3c1d5b920
Create Date: 2026-12-12 09:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "f8b4d2e6c031"
down_revision: str | None = "e7a3c1d5b920"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

LINKS = (("organization_id", "organizations"), ("task_id", "tasks"), ("run_id", "browser_runs"))


def upgrade() -> None:
    op.create_table(
        "app_files",
        sa.Column("id", sa.UUID(), nullable=False),
        *[sa.Column(name, sa.UUID(), nullable=False) for name, _ in LINKS],
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("mime_type", sa.String(100), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("path", sa.String(500), nullable=False),
        sa.Column("source", sa.String(8), nullable=False),
        sa.Column("check_status", sa.String(10), nullable=False),
        sa.Column("check_detail", sa.String(500), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "source IN ('download', 'new_tab', 'print')", name=op.f("ck_app_files_source")
        ),
        sa.CheckConstraint(
            "check_status IN ('matched', 'mismatch', 'unchecked')",
            name=op.f("ck_app_files_check_status"),
        ),
        *[
            sa.ForeignKeyConstraint(
                [name],
                [f"{target}.id"],
                name=op.f(f"fk_app_files_{name}_{target}"),
                ondelete="CASCADE",
            )
            for name, target in LINKS
        ],
        sa.PrimaryKeyConstraint("id", name=op.f("pk_app_files")),
    )
    for name, _ in LINKS:
        op.create_index(op.f(f"ix_app_files_{name}"), "app_files", [name])


def downgrade() -> None:
    op.drop_table("app_files")
