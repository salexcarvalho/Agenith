"""Brainstorm board analyses (feature 029)

Revision ID: 0022_brainstorm_analyses
Revises: 0021_brainstorm_lanes
Create Date: 2026-08-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0022_brainstorm_analyses"
down_revision: str | None = "0021_brainstorm_lanes"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "brainstorm_analyses",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column(
            "canvas_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_canvases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("agent_runs.id"), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("triggered_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("applied_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("approval_request_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_brainstorm_analyses_project_id", "brainstorm_analyses", ["project_id"])
    # FR-019/FR-020 as a schema invariant: at most one running-or-proposed analysis per
    # project; a concurrent second trigger loses this INSERT race cleanly.
    op.create_index(
        "uq_brainstorm_analyses_one_applicable",
        "brainstorm_analyses",
        ["project_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('running', 'proposed')"),
    )

    op.create_table(
        "brainstorm_analysis_groups",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("position", sa.String(), nullable=False),
        sa.Column("lane_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("brainstorm_lanes.id"), nullable=True),
    )
    op.create_index("ix_brainstorm_analysis_groups_analysis_id", "brainstorm_analysis_groups", ["analysis_id"])

    op.create_table(
        "brainstorm_analysis_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "analysis_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_analyses.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "group_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_analysis_groups.id", ondelete="CASCADE"),
            nullable=False,
        ),
        # Deliberately no FK to brainstorm_cards: a deleted card must surface as
        # `skipped` at apply time (FR-012), not vanish from the proposal.
        sa.Column("card_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("justification", sa.String(), nullable=False),
        sa.Column("resolution", sa.String(), nullable=False, server_default="pending"),
        sa.Column("resolved_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_brainstorm_analysis_entries_analysis_id", "brainstorm_analysis_entries", ["analysis_id"])
    op.create_unique_constraint(
        "uq_brainstorm_analysis_entries_analysis_card",
        "brainstorm_analysis_entries",
        ["analysis_id", "card_id"],
    )


def downgrade() -> None:
    op.drop_table("brainstorm_analysis_entries")
    op.drop_table("brainstorm_analysis_groups")
    op.drop_table("brainstorm_analyses")
