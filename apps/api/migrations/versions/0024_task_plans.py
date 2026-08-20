"""Task plans from specifications (feature 031)

Revision ID: 0024_task_plans
Revises: 0023_idea_specifications
Create Date: 2026-08-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0024_task_plans"
down_revision: str | None = "0023_idea_specifications"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    # 007's spec-link extensibility point gains its target (additive, nullable).
    op.add_column(
        "task_spec_refs",
        sa.Column(
            "specification_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("idea_specifications.id"),
            nullable=True,
        ),
    )

    op.create_table(
        "task_plans",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column(
            "specification_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("idea_specifications.id"), nullable=False,
        ),
        sa.Column("run_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("agent_runs.id"), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("generated_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("applied_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("board_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("column_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("approval_request_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_task_plans_project_id", "task_plans", ["project_id"])
    op.create_index("ix_task_plans_specification_id", "task_plans", ["specification_id"])
    op.create_index(
        "uq_task_plans_one_applicable",
        "task_plans",
        ["specification_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('generating', 'proposed')"),
    )

    op.create_table(
        "task_plan_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "plan_id", postgresql.UUID(as_uuid=True),
            sa.ForeignKey("task_plans.id", ondelete="CASCADE"), nullable=False,
        ),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.String(), nullable=False),
        sa.Column("priority", sa.String(), nullable=True),
        sa.Column("removed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_task_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tasks.id"), nullable=True),
    )
    op.create_index("ix_task_plan_entries_plan_id", "task_plan_entries", ["plan_id"])


def downgrade() -> None:
    op.drop_table("task_plan_entries")
    op.drop_table("task_plans")
    op.drop_column("task_spec_refs", "specification_id")
