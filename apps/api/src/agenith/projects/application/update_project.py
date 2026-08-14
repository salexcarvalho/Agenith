"""Update Project application service (rename and visibility change)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.projects.domain.entities import ProjectVisibility
from agenith.projects.domain.errors import InvalidVisibility, ProjectNotFound
from agenith.projects.infrastructure.repository import ProjectRepository


class UpdateProject:
    """Update a Project's name and/or visibility."""

    def __init__(self, project_repo: ProjectRepository):
        self.project_repo = project_repo

    def execute(
        self, project_id: uuid.UUID, name: str | None = None, visibility: str | None = None
    ):
        """Update a Project.

        Validates visibility if provided (PRIVATE or WORKSPACE).
        Updates only non-None fields.

        Raises:
            ProjectNotFound: if project doesn't exist.
            InvalidVisibility: if visibility is invalid.

        Returns:
            The updated Project.
        """
        project = self.project_repo.get_by_id(project_id)
        if not project:
            raise ProjectNotFound(f"Project {project_id} not found")

        # Validate visibility if provided
        vis_enum = None
        if visibility:
            try:
                vis_enum = ProjectVisibility(visibility)
            except ValueError:
                raise InvalidVisibility(f"Visibility must be PRIVATE or WORKSPACE, got {visibility}")

        now = datetime.now(UTC)
        updates: dict[str, object] = {"updated_at": now}

        if name is not None:
            updates["name"] = name
        if vis_enum is not None:
            updates["visibility"] = vis_enum

        updated = self.project_repo.update(project_id, **updates)
        if not updated:
            raise ProjectNotFound(f"Project {project_id} not found")

        return updated
