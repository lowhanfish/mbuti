"""Skill organisasi: berlaku untuk semua role yang punya akun aplikasinya (PLANNING 0.19)."""

import sqlalchemy as sa
from alembic import op

revision = "b8e4f0a2c635"
down_revision = "a7d3e9f1b524"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("uploaded_skills", sa.Column("app_origin", sa.String(300), nullable=True))
    op.alter_column("uploaded_skills", "agent_id", nullable=True)
    op.create_check_constraint(
        op.f("ck_uploaded_skills_scope"),
        "uploaded_skills",
        "(agent_id IS NULL) <> (app_origin IS NULL)",
    )


def downgrade() -> None:
    op.drop_constraint(op.f("ck_uploaded_skills_scope"), "uploaded_skills")
    op.execute("DELETE FROM uploaded_skills WHERE agent_id IS NULL")
    op.alter_column("uploaded_skills", "agent_id", nullable=False)
    op.drop_column("uploaded_skills", "app_origin")
