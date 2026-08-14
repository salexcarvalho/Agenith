"""Create Organization application service.

Validates organization name, creates Organization with auto-OWNER membership,
creates default Workspace. All transactionally per FR-001, FR-002, FR-017.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.memberships.domain.entities import OrganizationRole
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.organizations.domain.entities import Organization
from agenith.organizations.domain.errors import OrganizationNameInvalid
from agenith.organizations.infrastructure.repository import OrganizationRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class CreateOrganization:
    """Create an Organization with auto-membership and default Workspace."""

    MIN_NAME_LENGTH = 1
    MAX_NAME_LENGTH = 255

    def __init__(
        self,
        org_repo: OrganizationRepository,
        membership_repo: MembershipRepository,
        workspace_repo: WorkspaceRepository,
    ):
        self.org_repo = org_repo
        self.membership_repo = membership_repo
        self.workspace_repo = workspace_repo

    def execute(self, user_id: uuid.UUID, name: str) -> Organization:
        """Create an Organization, OWNER membership, and default Workspace (single transaction).

        Raises:
            OrganizationNameInvalid: if name is empty or exceeds max length.

        Returns:
            The created Organization.
        """
        # Validate name
        if not name or len(name.strip()) == 0 or len(name) > self.MAX_NAME_LENGTH:
            raise OrganizationNameInvalid(f"Organization name must be 1-{self.MAX_NAME_LENGTH} characters")

        now = datetime.now(UTC)
        org_id = uuid.uuid4()

        # Create Organization
        organization = self.org_repo.create(
            id=org_id,
            name=name,
            created_by=user_id,
            created_at=now,
            updated_at=now,
        )

        # Create OWNER membership for the creator
        self.membership_repo.create_organization_membership(
            id=uuid.uuid4(),
            organization_id=org_id,
            user_id=user_id,
            role=OrganizationRole.OWNER,
            created_at=now,
        )

        # Create default Workspace
        self.workspace_repo.create(
            id=uuid.uuid4(),
            organization_id=org_id,
            name="Default",
            is_default=True,
            created_by=user_id,
            created_at=now,
            updated_at=now,
        )

        return organization
