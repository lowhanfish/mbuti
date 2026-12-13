"""Jalur perintah WhatsApp lama dihapus: tabel wa_commands.

Revision ID: e1b4c7d9f302
Revises: d9a3b5c1e286
"""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "e1b4c7d9f302"
down_revision = "d9a3b5c1e286"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_table("wa_commands")


def downgrade() -> None:
    raise NotImplementedError("Jalur perintah lama sudah dihapus; pulihkan dari cadangan.")
