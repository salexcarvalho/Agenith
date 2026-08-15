"""Ideas (feature 006)

Revision ID: 0005_ideas_tables
Revises: 0004_user_preferences
Create Date: 2026-08-15

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0005_ideas_tables"
down_revision: str | Sequence[str] | None = "0004_user_preferences"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

IDEA_STATES = (
    "DRAFT",
    "PROPOSED",
    "IN_REVIEW",
    "APPROVED",
    "PLANNED",
    "IN_EXECUTION",
    "DONE",
    "REJECTED",
    "ARCHIVED",
)


def upgrade() -> None:
    op.execute(f"""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'idea_state') THEN
            CREATE TYPE idea_state AS ENUM({", ".join(f"'{s}'" for s in IDEA_STATES)});
        END IF;
    END $$;
    """)

    op.create_table(
        "ideas",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("tags", postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column(
            "state",
            postgresql.ENUM(*IDEA_STATES, name="idea_state", create_type=False),
            nullable=False,
            server_default="DRAFT",
        ),
        sa.Column("created_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_ideas_project_id", "ideas", ["project_id"])

    op.create_table(
        "idea_transitions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ideas.id"), nullable=False),
        sa.Column(
            "from_state", postgresql.ENUM(*IDEA_STATES, name="idea_state", create_type=False), nullable=False
        ),
        sa.Column(
            "to_state", postgresql.ENUM(*IDEA_STATES, name="idea_state", create_type=False), nullable=False
        ),
        sa.Column(
            "actor_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("rationale", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_idea_transitions_idea_id", "idea_transitions", ["idea_id"])

    op.create_table(
        "idea_comments",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ideas.id"), nullable=False),
        sa.Column(
            "author_user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("edited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_idea_comments_idea_id", "idea_comments", ["idea_id"])

    op.create_table(
        "idea_validation_artifacts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("idea_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("ideas.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_idea_validation_artifacts_idea_id", "idea_validation_artifacts", ["idea_id"])


def downgrade() -> None:
    op.drop_table("idea_validation_artifacts")
    op.drop_table("idea_comments")
    op.drop_table("idea_transitions")
    op.drop_table("ideas")
    op.execute("DROP TYPE IF EXISTS idea_state CASCADE;")
