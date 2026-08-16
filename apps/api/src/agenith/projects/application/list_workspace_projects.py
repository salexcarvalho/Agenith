"""List Projects in a Workspace application service.

Lists PRIVATE projects the caller is a member of + all WORKSPACE projects
with is_member flag, per FR-012 listing-only semantics.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from agenith.projects.domain.entities import Project
from agenith.projects.infrastructure.repository import ProjectRepository


@dataclass
class ProjectWithMembership:
    """Project with is_member flag for visibility semantics."""

    id: uuid.UUID
    name: str
    visibility: str
    is_member: bool
    archived_at: datetime | None = None

    @staticmethod
    def from_entity(project: Project, is_member: bool):
        """Convert a Project entity to ProjectWithMembership."""
        return ProjectWithMembership(
            id=project.id,
            name=project.name,
            visibility=project.visibility.value,
            is_member=is_member,
            archived_at=project.archived_at,
        )


class ListWorkspaceProjects:
    """List Projects visible to a user in a Workspace."""

    def __init__(self, project_repo: ProjectRepository):
        self.project_repo = project_repo

    def execute(
        self, user_id: uuid.UUID, workspace_id: uuid.UUID, include_archived: bool = False
    ) -> list[ProjectWithMembership]:
        """List Projects in a Workspace visible to the caller.

        Args:
            include_archived: when True, also returns archived Projects (feature 027) — the
                caller is responsible for presenting them distinctly (spec FR-006).

        Returns:
            List of ProjectWithMembership tuples (Project, is_member).
            - is_member=True: user has ProjectMembership (PRIVATE or WORKSPACE)
            - is_member=False: WORKSPACE visibility only, user is not a member
        """
        projects_with_membership = self.project_repo.list_visible_in_workspace(
            workspace_id, user_id, include_archived=include_archived
        )

        return [
            ProjectWithMembership.from_entity(project, is_member)
            for project, is_member in projects_with_membership
        ]
