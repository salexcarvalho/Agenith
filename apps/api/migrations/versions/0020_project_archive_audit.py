"""Project archive/restore audit events (feature 027)

Revision ID: 0020_project_archive_audit
Revises: 0019_user_lifecycle_state
Create Date: 2026-08-16

"""
from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0020_project_archive_audit"
down_revision: str | Sequence[str] | None = "0019_user_lifecycle_state"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

_NEW_AUDIT_EVENT_TYPES = (
    "project_archived",
    "project_restored",
)


def upgrade() -> None:
    for value in _NEW_AUDIT_EVENT_TYPES:
        op.execute(f"ALTER TYPE authorization_audit_event_type ADD VALUE IF NOT EXISTS '{value}'")


def downgrade() -> None:
    # Postgres has no ALTER TYPE ... DROP VALUE — new enum values are left in place on
    # downgrade (same accepted limitation documented in every migration since 0009).
    pass
