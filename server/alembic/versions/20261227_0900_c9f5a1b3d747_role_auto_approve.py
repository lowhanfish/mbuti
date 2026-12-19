"""Setelan per role: hasil tidak menunggu persetujuan (PLANNING 0.23f).

Revision ID: c9f5a1b3d747
Revises: b8e4f0a2c635
Create Date: 2026-12-27 09:00:00
"""

import sqlalchemy as sa
from alembic import op

revision = "c9f5a1b3d747"
down_revision = "b8e4f0a2c635"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "agents",
        sa.Column("auto_approve", sa.Boolean(), nullable=False, server_default="false"),
    )


def downgrade() -> None:
    op.drop_column("agents", "auto_approve")
