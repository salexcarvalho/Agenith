"""Task schedule fields (feature 034)

Additive columns feeding the Gantt view (035). No behavior change to Kanban.

Revision ID: 0026_task_schedule_fields
Revises: 0025_github_inbound_sync
Create Date: 2026-08-20
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0026_task_schedule_fields"
down_revision: str | Sequence[str] | None = "0025_github_inbound_sync"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("tasks", sa.Column("start_date", sa.Date(), nullable=True))
    op.add_column("tasks", sa.Column("estimate_days", sa.Numeric(6, 2), nullable=True))
    op.add_column(
        "tasks", sa.Column("milestone", sa.Boolean(), nullable=False, server_default=sa.false())
    )
    op.add_column(
        "tasks", sa.Column("progress", sa.SmallInteger(), nullable=False, server_default="0")
    )
    op.create_check_constraint("ck_tasks_progress_range", "tasks", "progress >= 0 AND progress <= 100")


def downgrade() -> None:
    op.drop_constraint("ck_tasks_progress_range", "tasks", type_="check")
    op.drop_column("tasks", "progress")
    op.drop_column("tasks", "milestone")
    op.drop_column("tasks", "estimate_days")
    op.drop_column("tasks", "start_date")
