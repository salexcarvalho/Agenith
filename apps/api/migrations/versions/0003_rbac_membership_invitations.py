"""RBAC, Membership & Invitations (feature 004)

Revision ID: 0003_rbac_membership_invitations
Revises: 0002_tenancy_tables
Create Date: 2026-08-14

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = "0003_rbac_membership_invitations"
down_revision: Union[str, Sequence[str], None] = "0002_tenancy_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Step 1: Extend organization_role enum with ADMIN and MEMBER via raw SQL
    # PostgreSQL allows ALTER TYPE ... ADD VALUE to add new enum values
    op.execute("""
    DO $$ BEGIN
        ALTER TYPE organization_role ADD VALUE 'ADMIN';
    EXCEPTION WHEN duplicate_object THEN NULL;
    END $$;
    """)
    op.execute("""
    DO $$ BEGIN
        ALTER TYPE organization_role ADD VALUE 'MEMBER';
    EXCEPTION WHEN duplicate_object THEN NULL;
    END $$;
    """)

    # Step 2: Create workspace_role enum via raw SQL with idempotent DO block
    op.execute("""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'workspace_role' AND typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')) THEN
            CREATE TYPE workspace_role AS ENUM('OWNER', 'ADMIN', 'MEMBER', 'VIEWER');
        END IF;
    END $$;
    """)

    # Step 3: Create project_role enum via raw SQL with idempotent DO block
    op.execute("""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'project_role' AND typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')) THEN
            CREATE TYPE project_role AS ENUM('PROJECT_MANAGER', 'EDITOR', 'MEMBER', 'VIEWER');
        END IF;
    END $$;
    """)

    # Step 4: Create invitation_state enum via raw SQL with idempotent DO block
    op.execute("""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'invitation_state' AND typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')) THEN
            CREATE TYPE invitation_state AS ENUM('pending', 'approved', 'rejected', 'accepted', 'expired', 'canceled');
        END IF;
    END $$;
    """)

    # Step 5: Create authorization_audit_event_type enum via raw SQL with idempotent DO block
    op.execute("""
    DO $$ BEGIN
        IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'authorization_audit_event_type' AND typnamespace = (SELECT oid FROM pg_namespace WHERE nspname = 'public')) THEN
            CREATE TYPE authorization_audit_event_type AS ENUM(
                'role_assigned',
                'invitation_proposed',
                'invitation_approved',
                'invitation_rejected',
                'invitation_accepted',
                'invitation_expired',
                'invitation_canceled',
                'membership_revoked'
            );
        END IF;
    END $$;
    """)

    # Step 6: Create workspace_memberships table with postgresql.ENUM(..., create_type=False)
    # to avoid SQLAlchemy trying to recreate the type we just created
    op.create_table(
        "workspace_memberships",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "workspace_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workspaces.id"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "role",
            postgresql.ENUM("OWNER", "ADMIN", "MEMBER", "VIEWER", name="workspace_role", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )
    op.create_index(
        "ix_workspace_membership_workspace_user",
        "workspace_memberships",
        ["workspace_id", "user_id"],
        unique=True,
    )

    # Step 7: Alter project_memberships table to add role and approver columns
    op.add_column(
        "project_memberships",
        sa.Column(
            "role",
            postgresql.ENUM("PROJECT_MANAGER", "EDITOR", "MEMBER", "VIEWER", name="project_role", create_type=False),
            nullable=False,
            server_default="PROJECT_MANAGER",
        ),
    )
    op.add_column(
        "project_memberships",
        sa.Column("approver", sa.Boolean(), nullable=False, server_default="false"),
    )
    # Remove the server defaults after the column is created
    op.alter_column("project_memberships", "role", server_default=None)

    # Step 8: Create project_invitations table
    op.create_table(
        "project_invitations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id"),
            nullable=False,
        ),
        sa.Column(
            "invitee_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "inviter_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "suggested_role",
            postgresql.ENUM("PROJECT_MANAGER", "EDITOR", "MEMBER", "VIEWER", name="project_role", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "state",
            postgresql.ENUM("pending", "approved", "rejected", "accepted", "expired", "canceled", name="invitation_state", create_type=False),
            nullable=False,
            server_default="pending",
        ),
        sa.Column(
            "proposed_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
        sa.Column(
            "decided_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "canceled_by_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
    )
    # Create partial unique index for pending invitations
    op.create_index(
        "ix_project_invitations_pending",
        "project_invitations",
        ["project_id", "invitee_user_id"],
        postgresql_where="state = 'pending'",
        unique=True,
    )

    # Step 9: Create authorization_audit_events table
    op.create_table(
        "authorization_audit_events",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "event_type",
            postgresql.ENUM(
                "role_assigned",
                "invitation_proposed",
                "invitation_approved",
                "invitation_rejected",
                "invitation_accepted",
                "invitation_expired",
                "invitation_canceled",
                "membership_revoked",
                name="authorization_audit_event_type",
                create_type=False,
            ),
            nullable=False,
        ),
        sa.Column(
            "actor_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=False,
        ),
        sa.Column(
            "subject_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id"),
            nullable=True,
        ),
        sa.Column(
            "organization_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("organizations.id"),
            nullable=True,
        ),
        sa.Column(
            "workspace_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("workspaces.id"),
            nullable=True,
        ),
        sa.Column(
            "project_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("projects.id"),
            nullable=True,
        ),
        sa.Column("event_metadata", postgresql.JSONB(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()
        ),
    )


def downgrade() -> None:
    op.drop_table("authorization_audit_events")
    op.execute("DROP TYPE IF EXISTS authorization_audit_event_type CASCADE")

    op.drop_index("ix_project_invitations_pending", "project_invitations")
    op.drop_table("project_invitations")
    op.execute("DROP TYPE IF EXISTS invitation_state CASCADE")

    # Remove columns from project_memberships
    op.drop_column("project_memberships", "approver")
    op.drop_column("project_memberships", "role")
    op.execute("DROP TYPE IF EXISTS project_role CASCADE")

    op.drop_index("ix_workspace_membership_workspace_user", "workspace_memberships")
    op.drop_table("workspace_memberships")
    op.execute("DROP TYPE IF EXISTS workspace_role CASCADE")

    # Revert organization_role enum - remove ADMIN and MEMBER values
    # PostgreSQL does not support removing values from enums, so we must recreate the type
    op.execute("ALTER TYPE organization_role RENAME TO organization_role_old")
    op.execute("CREATE TYPE organization_role AS ENUM('OWNER')")
    op.execute(
        """
        ALTER TABLE organization_memberships ALTER COLUMN role TYPE organization_role
        USING CASE
            WHEN role::text = 'OWNER' THEN 'OWNER'::organization_role
            ELSE 'OWNER'::organization_role
        END
        """
    )
    op.execute("DROP TYPE organization_role_old")
