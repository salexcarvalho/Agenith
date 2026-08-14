"""Tests for project visibility semantics (User Story 3)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

from agenith.projects.application.list_workspace_projects import ListWorkspaceProjects
from agenith.projects.domain.entities import Project, ProjectVisibility
from agenith.projects.infrastructure.repository import ProjectRepository


class TestProjectVisibility:
    """Tests for PRIVATE/WORKSPACE visibility semantics (T029, T032)."""

    def test_private_project_member_sees_full_access(self):
        """Test T032: PRIVATE project member can GET /projects/{id}."""
        user_id = uuid.uuid4()
        workspace_id = uuid.uuid4()

        private_project = Project(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            name="Private Project",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_project_repo = MagicMock(spec=ProjectRepository)
        # Member sees it in list_visible_in_workspace with is_member=True
        mock_project_repo.list_visible_in_workspace.return_value = [
            (private_project, True)
        ]

        service = ListWorkspaceProjects(mock_project_repo)
        results = service.execute(user_id=user_id, workspace_id=workspace_id)

        assert len(results) == 1
        assert results[0].is_member is True
        assert results[0].visibility == "PRIVATE"

    def test_workspace_project_shows_all_members_and_non_members(self):
        """Test T029: WORKSPACE projects appear in listings for all workspace members.

        Non-members see it with is_member=False (listing-only).
        Members see it with is_member=True (can read content).
        """
        user_id = uuid.uuid4()
        workspace_id = uuid.uuid4()

        workspace_project = Project(
            id=uuid.uuid4(),
            workspace_id=workspace_id,
            name="Workspace Project",
            visibility=ProjectVisibility.WORKSPACE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        # For a non-member user
        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.list_visible_in_workspace.return_value = [
            (workspace_project, False)
        ]

        service = ListWorkspaceProjects(mock_project_repo)
        results = service.execute(user_id=user_id, workspace_id=workspace_id)

        assert len(results) == 1
        assert results[0].is_member is False  # Non-member sees listing-only
        assert results[0].visibility == "WORKSPACE"

    def test_private_project_non_member_not_in_list(self):
        """Test T032: PRIVATE project non-member not listed in workspace projects."""
        user_id = uuid.uuid4()
        workspace_id = uuid.uuid4()

        # Repository returns empty for non-member user
        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.list_visible_in_workspace.return_value = []

        service = ListWorkspaceProjects(mock_project_repo)
        results = service.execute(user_id=user_id, workspace_id=workspace_id)

        assert len(results) == 0
