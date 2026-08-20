"""GitHub inbound sync (feature 033)

Additive per ADR-0014: webhook delivery dedup, mirrored ref items, mirror/divergence
columns on task_github_refs, per-project sync settings, and the org webhook secret.

Revision ID: 0025_github_inbound_sync
Revises: 0021_brainstorm_lanes
Create Date: 2026-08-20

NOTE: down_revision points at main's head (0021). When the 029-031 stack merges
(0022-0024), re-point this to 0024_task_plans (tasks.md T021).
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0025_github_inbound_sync"
down_revision: str | Sequence[str] | None = "0021_brainstorm_lanes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "webhook_deliveries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=False,
        ),
        sa.Column("delivery_id", sa.Text(), nullable=False),
        sa.Column("event", sa.Text(), nullable=False),
        sa.Column("outcome", sa.Text(), nullable=False),
        sa.Column(
            "received_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.UniqueConstraint("delivery_id", name="uq_webhook_deliveries_delivery_id"),
    )
    op.create_index(
        "ix_webhook_deliveries_organization_id", "webhook_deliveries", ["organization_id"]
    )

    op.create_table(
        "github_ref_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "ref_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("task_github_refs.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("kind", sa.Text(), nullable=False),  # pr | commit | check
        sa.Column("identifier", sa.Text(), nullable=False),  # PR number / sha / check name
        sa.Column("url", sa.Text(), nullable=True),
        sa.Column("state", sa.Text(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.UniqueConstraint("ref_id", "kind", "identifier", name="uq_github_ref_items_ref_kind_identifier"),
    )
    op.create_index("ix_github_ref_items_ref_id", "github_ref_items", ["ref_id"])

    op.add_column("task_github_refs", sa.Column("issue_state", sa.Text(), nullable=True))
    op.add_column(
        "task_github_refs",
        sa.Column("issue_state_updated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "task_github_refs",
        sa.Column("diverged", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    op.create_table(
        "project_sync_settings",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id"),
            nullable=False,
        ),
        sa.Column(
            "auto_move_on_issue_close", sa.Boolean(), nullable=False, server_default=sa.false()
        ),
        sa.Column("target_column_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column(
            "updated_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
            onupdate=sa.func.now(),
        ),
        sa.UniqueConstraint("project_id", name="uq_project_sync_settings_project_id"),
    )

    op.add_column(
        "github_connections", sa.Column("encrypted_webhook_secret", sa.LargeBinary(), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("github_connections", "encrypted_webhook_secret")
    op.drop_table("project_sync_settings")
    op.drop_column("task_github_refs", "diverged")
    op.drop_column("task_github_refs", "issue_state_updated_at")
    op.drop_column("task_github_refs", "issue_state")
    op.drop_index("ix_github_ref_items_ref_id", table_name="github_ref_items")
    op.drop_table("github_ref_items")
    op.drop_index("ix_webhook_deliveries_organization_id", table_name="webhook_deliveries")
    op.drop_table("webhook_deliveries")
