"""Project Memory (feature 014, extends the agents module)

Revision ID: 0013_agents_memory_tables
Revises: 0012_approvals_tables
Create Date: 2026-08-15

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0013_agents_memory_tables"
down_revision: str | Sequence[str] | None = "0012_approvals_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_AUDIT_EVENT_TYPES = (
    "memory_grant_created",
    "memory_grant_revoked",
    "memory_retention_policy_set",
    "memory_record_deleted",
)


def upgrade() -> None:
    for value in _NEW_AUDIT_EVENT_TYPES:
        op.execute(f"ALTER TYPE authorization_audit_event_type ADD VALUE IF NOT EXISTS '{value}'")

    op.create_table(
        "memory_records",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("source_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("source_agent_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_memory_records_project_id", "memory_records", ["project_id"])

    op.create_table(
        "memory_access_grants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("source_project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("target_project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("granted_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("revoked_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
    )
    op.create_index(
        "uq_memory_access_grant_active_pair",
        "memory_access_grants",
        ["source_project_id", "target_project_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )

    op.create_table(
        "memory_access_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("grant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("memory_access_grants.id"), nullable=False),
        sa.Column("accessed_by_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("accessed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_memory_access_logs_grant_id", "memory_access_logs", ["grant_id"])

    op.create_table(
        "memory_retention_policies",
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), primary_key=True),
        sa.Column("window_days", sa.Integer(), nullable=True),
        sa.Column("set_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table("memory_retention_policies")
    op.drop_index("ix_memory_access_logs_grant_id", table_name="memory_access_logs")
    op.drop_table("memory_access_logs")
    op.drop_index("uq_memory_access_grant_active_pair", table_name="memory_access_grants")
    op.drop_table("memory_access_grants")
    op.drop_index("ix_memory_records_project_id", table_name="memory_records")
    op.drop_table("memory_records")
    # Postgres has no ALTER TYPE ... DROP VALUE — new enum values are left in place on
    # downgrade (same accepted limitation documented in 0009/0011/0012's migrations).
