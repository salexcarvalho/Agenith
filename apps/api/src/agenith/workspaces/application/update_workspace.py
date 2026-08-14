"""Update Workspace application service (rename only in this feature)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.workspaces.domain.errors import WorkspaceNotFound
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class UpdateWorkspace:
    """Update a Workspace (rename)."""

    def __init__(self, workspace_repo: WorkspaceRepository):
        self.workspace_repo = workspace_repo

    def execute(self, workspace_id: uuid.UUID, name: str):
        """Rename a Workspace.

        Raises:
            WorkspaceNotFound: if workspace doesn't exist.

        Returns:
            The updated Workspace.
        """
        workspace = self.workspace_repo.get_by_id(workspace_id)
        if not workspace:
            raise WorkspaceNotFound(f"Workspace {workspace_id} not found")

        now = datetime.now(UTC)
        updated = self.workspace_repo.update(workspace_id, name=name, updated_at=now)

        if not updated:
            raise WorkspaceNotFound(f"Workspace {workspace_id} not found")

        return updated
