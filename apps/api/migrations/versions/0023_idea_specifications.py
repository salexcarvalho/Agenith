"""Idea specifications (feature 030)

Revision ID: 0023_idea_specifications
Revises: 0022_brainstorm_analyses
Create Date: 2026-08-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0023_idea_specifications"
down_revision: str | None = "0022_brainstorm_analyses"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "idea_specifications",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "idea_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ideas.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("sections", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("source_run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("agent_runs.id"), nullable=True),
        sa.Column("approval_request_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("approved_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("approved_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_idea_specifications_idea_id", "idea_specifications", ["idea_id"])
    op.create_unique_constraint(
        "uq_idea_specifications_idea_version", "idea_specifications", ["idea_id", "version"]
    )
    # Invariants as schema (data-model.md): one generation in flight, one current spec.
    op.create_index(
        "uq_idea_specifications_one_generating",
        "idea_specifications",
        ["idea_id"],
        unique=True,
        postgresql_where=sa.text("status = 'generating'"),
    )
    op.create_index(
        "uq_idea_specifications_one_current",
        "idea_specifications",
        ["idea_id"],
        unique=True,
        postgresql_where=sa.text("status = 'current'"),
    )


def downgrade() -> None:
    op.drop_table("idea_specifications")
