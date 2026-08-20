"""Guest role (feature 037, ADR-0015)

Additive enum value on project_role. PostgreSQL 12+ allows ADD VALUE inside a transaction
(the type was not created in this transaction). Downgrade is a no-op: removing an enum value
is not supported and the value being unused is harmless.

Revision ID: 0028_guest_role
Revises: 0021_brainstorm_lanes
Create Date: 2026-08-20

NOTE: down_revision points at main's head (0021). Re-point when earlier stacks merge.
"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0028_guest_role"
down_revision: str | Sequence[str] | None = "0021_brainstorm_lanes"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.execute("ALTER TYPE project_role ADD VALUE IF NOT EXISTS 'GUEST'")


def downgrade() -> None:
    pass
