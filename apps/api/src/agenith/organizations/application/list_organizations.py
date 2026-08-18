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

    def execute(self, user_id: uuid.UUID) -> list[tuple[Organization, str]]:
        """List Organizations where the user has a membership.

        Returns:
            (Organization, membership role) pairs — the contract's listing shape includes the
            caller's role so clients can gate owner-only UI without a follow-up request.
        """
        return self.org_repo.list_for_user_with_role(user_id)
