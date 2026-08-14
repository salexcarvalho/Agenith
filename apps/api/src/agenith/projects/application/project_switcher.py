"""Project Switcher application service.

Returns all projects where user has explicit ProjectMembership,
grouped by Workspace/Organization per FR-013.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from agenith.projects.infrastructure.repository import ProjectRepository


@dataclass
class ProjectSwitcherItem:
    """A project in the switcher."""

    id: uuid.UUID
    name: str
    workspace_id: uuid.UUID
    organization_id: uuid.UUID | None = None  # Set by home aggregation
    visibility: str | None = None


class ProjectSwitcher:
    """Project switcher service (membership-scoped)."""

    def __init__(self, project_repo: ProjectRepository):
        self.project_repo = project_repo

    def execute(self, user_id: uuid.UUID) -> list[ProjectSwitcherItem]:
        """Get all projects where user has explicit ProjectMembership.

        Returns:
            List of ProjectSwitcherItem (membership-scoped, not listing-scoped).
        """
        projects = self.project_repo.list_for_member(user_id, include_archived=False)

        return [
            ProjectSwitcherItem(
                id=p.id,
                name=p.name,
                workspace_id=p.workspace_id,
                visibility=p.visibility.value,
            )
            for p in projects
        ]
