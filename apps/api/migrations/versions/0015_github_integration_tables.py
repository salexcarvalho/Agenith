"""GitHub Integration (feature 016)

Revision ID: 0015_github_integration_tables
Revises: 0014_speckit_tables
Create Date: 2026-08-15

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0015_github_integration_tables"
down_revision: str | Sequence[str] | None = "0014_speckit_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_AUDIT_EVENT_TYPES = (
    "github_connection_created",
    "github_connection_revoked",
    "github_repository_linked",
    "github_issue_created",
)


def upgrade() -> None:
    for value in _NEW_AUDIT_EVENT_TYPES:
        op.execute(f"ALTER TYPE authorization_audit_event_type ADD VALUE IF NOT EXISTS '{value}'")

    op.create_table(
        "github_connections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
        sa.Column("encrypted_credential", sa.LargeBinary(), nullable=False),
        sa.Column("masked_display", sa.String(), nullable=False),
        sa.Column("github_account_login", sa.String(), nullable=False),
        sa.Column("connected_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index(
        "uq_github_connection_active_org",
        "github_connections",
        ["organization_id"],
        unique=True,
        postgresql_where=sa.text("revoked_at IS NULL"),
    )

    op.create_table(
        "github_repository_links",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=False),
        sa.Column(
            "connection_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("github_connections.id"), nullable=False
        ),
        sa.Column("repository_owner", sa.String(), nullable=False),
        sa.Column("repository_name", sa.String(), nullable=False),
        sa.Column("linked_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "project_id", "repository_owner", "repository_name", name="uq_github_repository_link_project_repo"
        ),
    )
    op.create_index("ix_github_repository_links_project_id", "github_repository_links", ["project_id"])

    op.add_column("task_github_refs", sa.Column("external_id", sa.String(), nullable=True))
    op.add_column("task_github_refs", sa.Column("external_url", sa.String(), nullable=True))
    op.add_column("task_github_refs", sa.Column("status", sa.String(), nullable=True))
    op.add_column(
        "task_github_refs", sa.Column("approval_request_id", postgresql.UUID(as_uuid=True), nullable=True)
    )
    op.add_column(
        "task_github_refs",
        sa.Column(
            "repository_link_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("github_repository_links.id"),
            nullable=True,
        ),
    )


def downgrade() -> None:
    op.drop_column("task_github_refs", "repository_link_id")
    op.drop_column("task_github_refs", "approval_request_id")
    op.drop_column("task_github_refs", "status")
    op.drop_column("task_github_refs", "external_url")
    op.drop_column("task_github_refs", "external_id")
    op.drop_index("ix_github_repository_links_project_id", table_name="github_repository_links")
    op.drop_table("github_repository_links")
    op.drop_index("uq_github_connection_active_org", table_name="github_connections")
    op.drop_table("github_connections")
    # Postgres has no ALTER TYPE ... DROP VALUE — new enum values are left in place on
    # downgrade (same accepted limitation documented in every migration since 0009).
