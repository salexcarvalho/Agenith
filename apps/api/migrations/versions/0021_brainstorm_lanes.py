"""Brainstorm lanes (feature 028)

Revision ID: 0021_brainstorm_lanes
Revises: 0020_project_archive_audit
Create Date: 2026-08-16
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0021_brainstorm_lanes"
down_revision: str | Sequence[str] | None = "0020_project_archive_audit"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "brainstorm_lanes",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "canvas_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_canvases.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("position", sa.Text(), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()
        ),
        sa.UniqueConstraint("canvas_id", "name", name="uq_brainstorm_lanes_canvas_id_name"),
    )
    op.create_index("ix_brainstorm_lanes_canvas_id", "brainstorm_lanes", ["canvas_id"])

    # Add lane_id to brainstorm_cards (nullable, RESTRICT)
    op.add_column(
        "brainstorm_cards",
        sa.Column(
            "lane_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_lanes.id", ondelete="RESTRICT"),
            nullable=True,
        ),
    )
    op.create_index("ix_brainstorm_cards_lane_id", "brainstorm_cards", ["lane_id"])


def downgrade() -> None:
    # Drop the index and column from brainstorm_cards first
    op.drop_index("ix_brainstorm_cards_lane_id", table_name="brainstorm_cards")
    op.drop_column("brainstorm_cards", "lane_id")

    # Drop the lane table
    op.drop_index("ix_brainstorm_lanes_canvas_id", table_name="brainstorm_lanes")
    op.drop_table("brainstorm_lanes")