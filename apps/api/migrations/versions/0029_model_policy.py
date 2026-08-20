"""Workspace model policy (feature 038)

Default/fallback model per workspace + per-agent overrides, always referencing
admin-managed catalog entries (product invariant).

Revision ID: 0029_model_policy
Revises: 0021_brainstorm_lanes
Create Date: 2026-08-20

NOTE: down_revision points at main's head (0021). Re-point when earlier stacks merge.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0029_model_policy"
down_revision: str | Sequence[str] | None = "0021_brainstorm_lanes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "workspace_model_policies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workspace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column(
            "default_entry_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ai_model_catalog_entries.id"),
            nullable=False,
        ),
        sa.Column(
            "fallback_entry_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ai_model_catalog_entries.id"),
            nullable=True,
        ),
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
        sa.UniqueConstraint("workspace_id", name="uq_workspace_model_policies_workspace"),
    )
    op.create_table(
        "agent_model_overrides",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workspace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column("agent_id", sa.Text(), nullable=False),
        sa.Column(
            "entry_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ai_model_catalog_entries.id"),
            nullable=False,
        ),
        sa.UniqueConstraint("workspace_id", "agent_id", name="uq_agent_model_overrides_workspace_agent"),
    )


def downgrade() -> None:
    op.drop_table("agent_model_overrides")
    op.drop_table("workspace_model_policies")
