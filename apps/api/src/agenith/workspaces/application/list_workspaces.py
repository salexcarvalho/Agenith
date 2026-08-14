"""List Workspaces application service."""

from __future__ import annotations

import uuid

from agenith.workspaces.domain.entities import Workspace
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class ListWorkspaces:
    """List Workspaces in an Organization."""

    def __init__(self, workspace_repo: WorkspaceRepository):
        self.workspace_repo = workspace_repo

    def execute(self, organization_id: uuid.UUID, include_archived: bool = False) -> list[Workspace]:
        """List Workspaces in an Organization.

        Caller must verify OrganizationMembership via dependency layer.

        Args:
            organization_id: The organization to list workspaces for.
            include_archived: If True, include archived workspaces. Default False.

        Returns:
            List of Workspaces.
        """
        return self.workspace_repo.list_for_organization(organization_id, include_archived=include_archived)
