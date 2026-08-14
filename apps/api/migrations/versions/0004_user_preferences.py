"""User Preferences (feature 005)

Revision ID: 0004_user_preferences
Revises: 0003_rbac_membership_invitations
Create Date: 2026-08-14

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0004_user_preferences"
down_revision: Union[str, Sequence[str], None] = "0003_rbac_membership_invitations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create locale enum
    op.execute("""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'locale') THEN
            CREATE TYPE locale AS ENUM('en-US', 'pt-BR');
        END IF;
    END $$;
    """)

    # Create theme enum
    op.execute("""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'theme') THEN
            CREATE TYPE theme AS ENUM('light', 'dark', 'system');
        END IF;
    END $$;
    """)

    # Create user_preferences table
    op.create_table(
        "user_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column(
            "locale",
            postgresql.ENUM("en-US", "pt-BR", name="locale", create_type=False),
            nullable=False,
            server_default="en-US",
        ),
        sa.Column(
            "theme",
            postgresql.ENUM("light", "dark", "system", name="theme", create_type=False),
            nullable=False,
            server_default="system",
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )

    # Create unique index on user_id
    op.create_unique_constraint("uq_user_preferences_user_id", "user_preferences", ["user_id"])


def downgrade() -> None:
    # Drop the table
    op.drop_table("user_preferences")

    # Drop enums
    op.execute("DROP TYPE IF EXISTS theme CASCADE;")
    op.execute("DROP TYPE IF EXISTS locale CASCADE;")
