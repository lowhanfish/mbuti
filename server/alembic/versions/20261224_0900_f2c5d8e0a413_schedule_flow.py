"""Tugas rutin boleh memakai alur manajer (PLANNING 0.23l, tahap 3)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "f2c5d8e0a413"
down_revision = "e1b4c7d9f302"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("schedules", sa.Column("flow_id", postgresql.UUID(as_uuid=True), nullable=True))
    op.create_foreign_key(
        "fk_schedules_flow_id_manager_flows",
        "schedules",
        "manager_flows",
        ["flow_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_schedules_flow_id_manager_flows", "schedules", type_="foreignkey")
    op.drop_column("schedules", "flow_id")
