"""Restore Project application service (feature 027 — mirrors archive_project.py)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.projects.domain.errors import ProjectNotFound
from agenith.projects.infrastructure.repository import ProjectRepository


class RestoreProject:
    """Restore an archived Project (clears archived_at)."""

    def __init__(self, project_repo: ProjectRepository):
        self.project_repo = project_repo

    def execute(self, project_id: uuid.UUID):
        """Restore a Project by clearing archived_at.

        Raises:
            ProjectNotFound: if project doesn't exist.

        Returns:
            The restored Project.
        """
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFound(f"Project {project_id} not found")

        now = datetime.now(UTC)
        updated = self.project_repo.update(project_id, archived_at=None, updated_at=now)

        if not updated:
            raise ProjectNotFound(f"Project {project_id} not found")

        return updated
