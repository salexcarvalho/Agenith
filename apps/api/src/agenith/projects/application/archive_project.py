"""Archive Project application service."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.projects.domain.errors import ProjectNotFound
from agenith.projects.infrastructure.repository import ProjectRepository


class ArchiveProject:
    """Archive a Project (sets archived_at)."""

    def __init__(self, project_repo: ProjectRepository):
        self.project_repo = project_repo

    def execute(self, project_id: uuid.UUID):
        """Archive a Project by setting archived_at.

        Raises:
            ProjectNotFound: if project doesn't exist.

        Returns:
            The archived Project.
        """
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFound(f"Project {project_id} not found")

        now = datetime.now(UTC)
        updated = self.project_repo.update(project_id, archived_at=now, updated_at=now)

        if not updated:
            raise ProjectNotFound(f"Project {project_id} not found")

        return updated
