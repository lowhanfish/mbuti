"""Lampiran pada pesan WhatsApp keluar: berkas hasil yang diminta pemilik lewat WhatsApp

Revision ID: d3a7b9c5e628
Revises: c2f6a8b4d517
Create Date: 2026-12-04 14:10:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "d3a7b9c5e628"
down_revision: str | None = "c2f6a8b4d517"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "wa_messages",
        sa.Column("attachment", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("wa_messages", "attachment")
