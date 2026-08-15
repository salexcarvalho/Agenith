"""Brainstorm (feature 009)

Revision ID: 0008_brainstorm_tables
Revises: 0007_file_attachments
Create Date: 2026-08-15

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0008_brainstorm_tables"
down_revision: str | Sequence[str] | None = "0007_file_attachments"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "brainstorm_canvases",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("project_id", name="uq_brainstorm_canvases_project_id"),
    )

    op.create_table(
        "brainstorm_cards",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "canvas_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_canvases.id"),
            nullable=False,
        ),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ideas.id"), nullable=False),
        sa.Column("position_x", sa.Numeric(12, 4), nullable=False),
        sa.Column("position_y", sa.Numeric(12, 4), nullable=False),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("ai_validation_ref", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index("ix_brainstorm_cards_canvas_id", "brainstorm_cards", ["canvas_id"])

    op.create_table(
        "brainstorm_edges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "canvas_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_canvases.id"),
            nullable=False,
        ),
        sa.Column(
            "from_card_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_cards.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "to_card_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("brainstorm_cards.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_brainstorm_edges_canvas_id", "brainstorm_edges", ["canvas_id"])


def downgrade() -> None:
    op.drop_table("brainstorm_edges")
    op.drop_table("brainstorm_cards")
    op.drop_table("brainstorm_canvases")
