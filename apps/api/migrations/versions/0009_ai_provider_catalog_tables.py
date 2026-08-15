"""AI Provider & Model Catalog (feature 010)

Revision ID: 0009_ai_provider_catalog_tables
Revises: 0008_brainstorm_tables
Create Date: 2026-08-15

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0009_ai_provider_catalog_tables"
down_revision: str | Sequence[str] | None = "0008_brainstorm_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_AUDIT_EVENT_TYPES = (
    "ai_credential_configured",
    "ai_credential_rotated",
    "ai_credential_removed",
    "ai_model_registered",
    "ai_model_enabled",
    "ai_model_disabled",
    "ai_workspace_override_permission_changed",
    "ai_workspace_override_set",
    "ai_workspace_override_removed",
)


def upgrade() -> None:
    for value in _NEW_AUDIT_EVENT_TYPES:
        op.execute(f"ALTER TYPE authorization_audit_event_type ADD VALUE IF NOT EXISTS '{value}'")

    op.create_table(
        "ai_provider_credentials",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False
        ),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("encrypted_value", sa.LargeBinary(), nullable=False),
        sa.Column("masked_display", sa.String(), nullable=False),
        sa.Column(
            "configured_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("organization_id", "provider", name="uq_ai_provider_credentials_org_provider"),
    )

    op.create_table(
        "ai_model_catalog_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "organization_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False
        ),
        sa.Column(
            "provider_credential_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ai_provider_credentials.id"),
            nullable=False,
        ),
        sa.Column("model_id", sa.String(), nullable=False),
        sa.Column("capabilities", postgresql.JSONB(), nullable=False, server_default="{}"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column(
            "registered_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "organization_id",
            "provider_credential_id",
            "model_id",
            name="uq_ai_catalog_org_credential_model",
        ),
    )

    op.create_table(
        "ai_workspace_model_overrides",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workspace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), nullable=False
        ),
        sa.Column(
            "catalog_entry_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("ai_model_catalog_entries.id"),
            nullable=False,
        ),
        sa.Column(
            "disabled_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint(
            "workspace_id", "catalog_entry_id", name="uq_ai_workspace_override_workspace_entry"
        ),
    )

    op.create_table(
        "ai_workspace_override_permissions",
        sa.Column("workspace_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("workspaces.id"), primary_key=True),
        sa.Column("override_permitted", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("granted_by", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=True),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_table("ai_workspace_override_permissions")
    op.drop_table("ai_workspace_model_overrides")
    op.drop_table("ai_model_catalog_entries")
    op.drop_table("ai_provider_credentials")
    # Postgres has no ALTER TYPE ... DROP VALUE — new enum values are left in place on
    # downgrade, harmless since nothing references them once the tables above are gone.
