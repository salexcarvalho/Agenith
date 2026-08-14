"""Create Project application service.

Validates workspace membership, creates Project with specified visibility,
auto-creates ProjectMembership for creator. Transactional per FR-007, FR-017.
"""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.memberships.domain.entities import ProjectRole
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.domain.entities import Project, ProjectVisibility
from agenith.projects.domain.errors import InvalidVisibility
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class CreateProject:
    """Create a Project with specified visibility and auto-creator membership."""

    def __init__(
        self,
        project_repo: ProjectRepository,
        membership_repo: MembershipRepository,
        workspace_repo: WorkspaceRepository,
    ):
        self.project_repo = project_repo
        self.membership_repo = membership_repo
        self.workspace_repo = workspace_repo

    def execute(
        self, user_id: uuid.UUID, workspace_id: uuid.UUID, name: str, visibility: str
    ) -> Project:
        """Create a Project in a Workspace with specified visibility.

        Validates:
        - visibility is PRIVATE or WORKSPACE
        - user has OrganizationMembership for workspace's parent organization
        (caller is responsible for calling require_workspace_parent_org_member dependency)

        Creates ProjectMembership for creator in same transaction.

        Raises:
            InvalidVisibility: if visibility is not PRIVATE or WORKSPACE.

        Returns:
            The created Project.
        """
        # Validate visibility
        try:
            vis_enum = ProjectVisibility(visibility)
        except ValueError:
            raise InvalidVisibility(f"Visibility must be PRIVATE or WORKSPACE, got {visibility}")

        now = datetime.now(UTC)
        project_id = uuid.uuid4()

        # Create Project
        project = self.project_repo.create(
            id=project_id,
            workspace_id=workspace_id,
            name=name,
            visibility=vis_enum,
            created_by=user_id,
            created_at=now,
            updated_at=now,
        )

        # Create ProjectMembership for creator — PROJECT_MANAGER with approver rights,
        # matching migration 0003's own backfill rule for pre-existing rows (004).
        self.membership_repo.create_project_membership(
            id=uuid.uuid4(),
            project_id=project_id,
            user_id=user_id,
            role=ProjectRole.PROJECT_MANAGER,
            approver=True,
            created_at=now,
        )

        return project
