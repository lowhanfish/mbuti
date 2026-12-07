"""Asal lampiran: unggahan pengguna atau hasil ruang kerja."""

import sqlalchemy as sa
from alembic import op

revision = "b7e1f3a9c064"
down_revision = "a6d0e2f8b953"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "task_attachments",
        sa.Column("source", sa.String(length=12), server_default="unggah", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("task_attachments", "source")
