"""Hapus alur lama (E4b/E4c) yang sudah dilebur ke kerja di aplikasi

Data yang ikut terhapus: alur, putaran belajar atau pemutaran ulang, kolom alur pada tugas dan
jadwal, dan catatan jejak audit tentang alur. Tidak bisa dikembalikan; `downgrade` hanya
membuat ulang bentuk kosongnya (kode audit `aplikasi.*` tidak diubah kembali).

Revision ID: b1e5c7a3d986
Revises: a9c5e3f7d142
Create Date: 2026-12-14 09:00:00

"""

import shutil
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "b1e5c7a3d986"
down_revision: str | None = "a9c5e3f7d142"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

STATUS = "ck_browser_runs_status"
MODE = "ck_browser_runs_mode"
STATUSES = (
    "queued",
    "running",
    "waiting_approval",
    "waiting_otp",
    "waiting_answer",
    "succeeded",
    "failed",
    "stopped",
)
OLD_STATUSES = (*STATUSES, "needs_repair")
OLD_MODES = ("learn", "replay", "repair", "live")
FLOW_STATUSES = ("learning", "review", "approved", "needs_repair", "failed")


def _forget_evidence(flows: list[tuple]) -> None:
    """Tangkapan layar milik alur yang dihapus; folder per alur di bawah folder unggahan."""
    from app.services.knowledge import storage

    for organization_id, flow_id in flows:
        shutil.rmtree(storage.path_of(f"{organization_id}/browser/{flow_id}"), ignore_errors=True)


def upgrade() -> None:
    flows = list(op.get_bind().execute(sa.text("SELECT organization_id, id FROM browser_flows")))
    # Putaran alur menyebut alurnya; yang tersisa hanya putaran kerja di aplikasi
    op.execute("DELETE FROM browser_runs WHERE mode <> 'live'")
    op.drop_constraint(op.f(MODE), "browser_runs", type_="check")
    op.drop_constraint(op.f(STATUS), "browser_runs", type_="check")
    op.create_check_constraint(op.f(STATUS), "browser_runs", f"status IN {STATUSES}")
    op.drop_index(op.f("ix_browser_runs_flow_id"), table_name="browser_runs")
    op.drop_constraint(
        op.f("fk_browser_runs_flow_id_browser_flows"), "browser_runs", type_="foreignkey"
    )
    for column in ("flow_id", "flow_version", "mode", "force_approval", "approved_step"):
        op.drop_column("browser_runs", column)
    for column in ("agent_id", "task_id", "step_id"):
        op.alter_column("browser_runs", column, existing_type=sa.UUID(), nullable=False)
    op.drop_table("browser_flows")
    # Jejak audit: tindakan alur lama dihapus, yang tersisa berganti awalan
    op.execute(
        "DELETE FROM audit_logs WHERE action IN "
        "('alur.belajar', 'alur.setujui', 'alur.jalankan', 'alur.persetujuan', 'alur.hapus')"
    )
    op.execute(
        "UPDATE audit_logs SET action = 'aplikasi.' || substr(action, 6) WHERE action LIKE 'alur.%'"
    )
    op.drop_column("tasks", "flow")
    op.drop_column("tasks", "flow_stage")
    op.drop_column("schedules", "flow")
    _forget_evidence(flows)


def downgrade() -> None:
    op.add_column(
        "schedules", sa.Column("flow", postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )
    op.add_column("tasks", sa.Column("flow_stage", sa.String(8), nullable=True))
    op.add_column(
        "tasks", sa.Column("flow", postgresql.JSONB(astext_type=sa.Text()), nullable=True)
    )
    op.create_table(
        "browser_flows",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("agent_id", sa.UUID(), nullable=False),
        sa.Column("account_id", sa.UUID(), nullable=True),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("goal", sa.String(1000), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column(
            "inputs", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False
        ),
        sa.Column(
            "steps", postgresql.JSONB(), server_default=sa.text("'[]'::jsonb"), nullable=False
        ),
        sa.Column("note", sa.String(500), nullable=False),
        sa.Column("trusted_submit", sa.Boolean(), nullable=False),
        sa.Column("successful_runs", sa.Integer(), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("approved_by_member_id", sa.UUID(), nullable=True),
        sa.Column("created_by_member_id", sa.UUID(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.CheckConstraint(f"status IN {FLOW_STATUSES}", name=op.f("ck_browser_flows_status")),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["organizations.id"],
            name=op.f("fk_browser_flows_organization_id_organizations"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["agent_id"],
            ["agents.id"],
            name=op.f("fk_browser_flows_agent_id_agents"),
            ondelete="CASCADE",
        ),
        sa.ForeignKeyConstraint(
            ["account_id"],
            ["vault_accounts.id"],
            name=op.f("fk_browser_flows_account_id_vault_accounts"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["approved_by_member_id"],
            ["memberships.id"],
            name=op.f("fk_browser_flows_approved_by_member_id_memberships"),
            ondelete="SET NULL",
        ),
        sa.ForeignKeyConstraint(
            ["created_by_member_id"],
            ["memberships.id"],
            name=op.f("fk_browser_flows_created_by_member_id_memberships"),
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_browser_flows")),
    )
    for column in ("organization_id", "agent_id", "account_id"):
        op.create_index(op.f(f"ix_browser_flows_{column}"), "browser_flows", [column])
    for column in ("agent_id", "task_id", "step_id"):
        op.alter_column("browser_runs", column, existing_type=sa.UUID(), nullable=True)
    op.add_column("browser_runs", sa.Column("approved_step", sa.Integer(), nullable=True))
    op.add_column(
        "browser_runs",
        sa.Column("force_approval", sa.Boolean(), server_default=sa.text("false"), nullable=False),
    )
    op.add_column(
        "browser_runs", sa.Column("mode", sa.String(8), server_default="live", nullable=False)
    )
    op.add_column(
        "browser_runs", sa.Column("flow_version", sa.Integer(), server_default="0", nullable=False)
    )
    op.add_column("browser_runs", sa.Column("flow_id", sa.UUID(), nullable=True))
    op.create_foreign_key(
        op.f("fk_browser_runs_flow_id_browser_flows"),
        "browser_runs",
        "browser_flows",
        ["flow_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index(op.f("ix_browser_runs_flow_id"), "browser_runs", ["flow_id"])
    op.drop_constraint(op.f(STATUS), "browser_runs", type_="check")
    op.create_check_constraint(op.f(STATUS), "browser_runs", f"status IN {OLD_STATUSES}")
    op.create_check_constraint(op.f(MODE), "browser_runs", f"mode IN {OLD_MODES}")
