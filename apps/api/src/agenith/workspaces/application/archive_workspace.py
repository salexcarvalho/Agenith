"""Archive Workspace application service.

Validates that the workspace has zero active (non-archived) projects before archiving.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.workspaces.domain.errors import WorkspaceHasActiveProjects, WorkspaceNotFound
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class ArchiveWorkspace:
    """Archive a Workspace (blocks if active projects exist)."""

    def __init__(self, workspace_repo: WorkspaceRepository):
        self.workspace_repo = workspace_repo

    def execute(self, workspace_id: uuid.UUID):
        """Archive a Workspace.

        Checks that zero active projects exist. Per FR-006, the default workspace
        is subject to the same rule (no special case).

        Raises:
            WorkspaceNotFound: if workspace doesn't exist.
            WorkspaceHasActiveProjects: if workspace has ≥1 active projects (409).

        Returns:
            The archived Workspace.
        """
        workspace = self.workspace_repo.get_by_id(workspace_id)
        if not workspace:
            raise WorkspaceNotFound(f"Workspace {workspace_id} not found")

        # Check for active projects
        active_count = self.workspace_repo.count_active_projects(workspace_id)
        if active_count > 0:
            raise WorkspaceHasActiveProjects(active_count)

        now = datetime.now(UTC)
        updated = self.workspace_repo.update(workspace_id, archived_at=now, updated_at=now)

        if not updated:
            raise WorkspaceNotFound(f"Workspace {workspace_id} not found")

        return updated
