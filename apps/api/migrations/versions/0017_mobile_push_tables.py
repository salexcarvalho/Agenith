"""Mobile Push (feature 020)

Revision ID: 0017_mobile_push_tables
Revises: 0016_notifications_tables
Create Date: 2026-08-15

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0017_mobile_push_tables"
down_revision: str | Sequence[str] | None = "0016_notifications_tables"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "device_registrations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("platform", sa.String(), nullable=False),
        sa.Column("push_token", sa.String(), nullable=False),
        sa.Column("status", sa.String(), nullable=False, server_default="active"),
        sa.Column("registered_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("user_id", "push_token", name="uq_device_registrations_user_token"),
    )
    op.create_index("ix_device_registrations_user_id", "device_registrations", ["user_id"])

    op.add_column(
        "notification_deliveries",
        sa.Column(
            "device_registration_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("device_registrations.id"),
            nullable=True,
        ),
    )

    # notification_preferences: composite PK (user_id, category) -> surrogate `id` PK, so a user
    # can have both a category-default row (project_id NULL) and Project-scoped override rows for
    # the same category (data-model.md Resolution order, feature 020 FR-011).
    op.drop_constraint("notification_preferences_pkey", "notification_preferences", type_="primary")
    op.add_column(
        "notification_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
    )
    op.create_primary_key("pk_notification_preferences", "notification_preferences", ["id"])
    op.add_column(
        "notification_preferences",
        sa.Column("push_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "notification_preferences",
        sa.Column("project_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("projects.id"), nullable=True),
    )
    op.create_index(
        "uq_notification_preferences_default",
        "notification_preferences",
        ["user_id", "category"],
        unique=True,
        postgresql_where=sa.text("project_id IS NULL"),
    )
    op.create_index(
        "uq_notification_preferences_project_scoped",
        "notification_preferences",
        ["user_id", "category", "project_id"],
        unique=True,
        postgresql_where=sa.text("project_id IS NOT NULL"),
    )


def downgrade() -> None:
    op.drop_index("uq_notification_preferences_project_scoped", table_name="notification_preferences")
    op.drop_index("uq_notification_preferences_default", table_name="notification_preferences")
    op.drop_column("notification_preferences", "project_id")
    op.drop_column("notification_preferences", "push_enabled")
    op.drop_constraint("pk_notification_preferences", "notification_preferences", type_="primary")
    op.drop_column("notification_preferences", "id")
    op.create_primary_key("notification_preferences_pkey", "notification_preferences", ["user_id", "category"])

    op.drop_column("notification_deliveries", "device_registration_id")

    op.drop_index("ix_device_registrations_user_id", table_name="device_registrations")
    op.drop_table("device_registrations")
