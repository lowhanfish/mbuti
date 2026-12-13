"""Alur milik manajer: relasinya hanya berlaku untuk tugas yang memakainya (PLANNING 0.23l)."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "d9a3b5c1e286"
down_revision = "c8f2a4b0d175"
branch_labels = None
depends_on = None

INDEXES = (
    ("uq_agent_relations_agent_target", "target_agent_id"),
    ("uq_agent_relations_member_target", "target_member_id"),
)


def _indexes(columns: tuple[str, ...], **options) -> None:
    for name, target in INDEXES:
        op.drop_index(name, table_name="agent_relations")
        op.create_index(
            name,
            "agent_relations",
            ["source_agent_id", target, "relation_type", *columns],
            unique=True,
            postgresql_where=sa.text(f"deleted_at IS NULL AND {target} IS NOT NULL"),
            **options,
        )


def upgrade() -> None:
    op.create_table(
        "manager_flows",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("description", sa.String(length=300), nullable=False),
        sa.Column("steps", postgresql.JSONB(), nullable=False),
        sa.Column("final_approval", sa.Boolean(), nullable=False),
        sa.Column("created_by_member_id", sa.UUID(), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_manager_flows_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_member_id"],
            ["memberships.id"],
            name=op.f("fk_manager_flows_created_by_member_id_memberships"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_manager_flows")),
    )
    op.create_index("ix_manager_flows_organization_id", "manager_flows", ["organization_id"])
    for table, action in (("agent_relations", "CASCADE"), ("tasks", "SET NULL")):
        op.add_column(table, sa.Column("flow_id", sa.UUID(), nullable=True))
        op.create_foreign_key(
            op.f(f"fk_{table}_flow_id_manager_flows"),
            table,
            "manager_flows",
            ["flow_id"],
            ["id"],
            ondelete=action,
        )
    _indexes(("flow_id",), postgresql_nulls_not_distinct=True)


def downgrade() -> None:
    op.execute("DELETE FROM agent_relations WHERE flow_id IS NOT NULL")
    _indexes(())
    for table in ("agent_relations", "tasks"):
        op.drop_column(table, "flow_id")
    op.drop_table("manager_flows")
