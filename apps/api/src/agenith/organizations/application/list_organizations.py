"""List Organizations application service.

Lists only Organizations where the caller has a membership.
"""

from __future__ import annotations

import uuid

from agenith.organizations.domain.entities import Organization
from agenith.organizations.infrastructure.repository import OrganizationRepository


class ListOrganizations:
    """List Organizations accessible to a user."""

    def __init__(self, org_repo: OrganizationRepository):
        self.org_repo = org_repo

    def execute(self, user_id: uuid.UUID) -> list[Organization]:
        """List Organizations where the user has a membership.

        Returns:
            List of Organization entities.
        """
        return self.org_repo.list_for_user(user_id)
