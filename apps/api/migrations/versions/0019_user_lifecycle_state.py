"""User Account Lifecycle (feature 025)

Revision ID: 0019_user_lifecycle_state
Revises: 0018_user_profiles
Create Date: 2026-08-16

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0019_user_lifecycle_state"
down_revision: str | Sequence[str] | None = "0018_user_profiles"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'user_lifecycle_state') THEN
            CREATE TYPE user_lifecycle_state AS ENUM('active', 'inactive', 'deleted');
        END IF;
    END $$;
    """)

    op.execute(
        "ALTER TYPE authorization_audit_event_type ADD VALUE IF NOT EXISTS 'ownership_transferred'"
    )

    op.add_column(
        "users",
        sa.Column(
            "lifecycle_state",
            postgresql.ENUM(
                "active", "inactive", "deleted", name="user_lifecycle_state", create_type=False
            ),
            nullable=False,
            server_default="active",
        ),
    )
    op.add_column(
        "users",
        sa.Column(
            "deactivated_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
    )
    op.add_column(
        "users",
        sa.Column("lifecycle_changed_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "lifecycle_changed_at")
    op.drop_column("users", "deactivated_by_user_id")
    op.drop_column("users", "lifecycle_state")
    op.execute("DROP TYPE IF EXISTS user_lifecycle_state CASCADE;")
