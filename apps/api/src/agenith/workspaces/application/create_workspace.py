"""Create Workspace application service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.workspaces.domain.entities import Workspace
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class CreateWorkspace:
    """Create a Workspace in an Organization."""

    def __init__(self, workspace_repo: WorkspaceRepository):
        self.workspace_repo = workspace_repo

    def execute(self, organization_id: uuid.UUID, user_id: uuid.UUID, name: str) -> Workspace:
        """Create a Workspace.

        Caller must verify OrganizationMembership via dependency layer.

        Returns:
            The created Workspace.
        """
        now = datetime.now(UTC)

        workspace = self.workspace_repo.create(
            id=uuid.uuid4(),
            organization_id=organization_id,
            name=name,
            is_default=False,
            created_by=user_id,
            created_at=now,
            updated_at=now,
        )

        return workspace
