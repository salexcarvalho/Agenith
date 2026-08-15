"""SpecKit Product Integration (feature 015)

Revision ID: 0014_speckit_tables
Revises: 0013_agents_memory_tables
Create Date: 2026-08-15

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0014_speckit_tables"
down_revision: str | Sequence[str] | None = "0013_agents_memory_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_AUDIT_EVENT_TYPES = (
    "speckit_context_assembled",
    "speckit_export_requested",
    "speckit_export_finalized",
)


def upgrade() -> None:
    for value in _NEW_AUDIT_EVENT_TYPES:
        op.execute(f"ALTER TYPE authorization_audit_event_type ADD VALUE IF NOT EXISTS '{value}'")

    op.create_table(
        "speckit_contexts",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column("content_snapshot", sa.Text(), nullable=False),
        sa.Column("assembled_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("submitted_for_export", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("approval_request_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.create_index("ix_speckit_contexts_project_id", "speckit_contexts", ["project_id"])

    op.create_table(
        "speckit_draft_suggestions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "context_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("speckit_contexts.id"), nullable=False
        ),
        sa.Column("source_run_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("suggested_content", sa.Text(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index(
        "ix_speckit_draft_suggestions_context_id", "speckit_draft_suggestions", ["context_id"]
    )

    op.create_table(
        "speckit_exports",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column(
            "context_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("speckit_contexts.id"), nullable=False
        ),
        sa.Column("approval_request_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("export_content", sa.Text(), nullable=False),
        sa.Column("version_label", sa.String(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_speckit_exports_project_id", "speckit_exports", ["project_id"])


def downgrade() -> None:
    op.drop_index("ix_speckit_exports_project_id", table_name="speckit_exports")
    op.drop_table("speckit_exports")
    op.drop_index("ix_speckit_draft_suggestions_context_id", table_name="speckit_draft_suggestions")
    op.drop_table("speckit_draft_suggestions")
    op.drop_index("ix_speckit_contexts_project_id", table_name="speckit_contexts")
    op.drop_table("speckit_contexts")
    # Postgres has no ALTER TYPE ... DROP VALUE — new enum values are left in place on
    # downgrade (same accepted limitation documented in every migration since 0009).
