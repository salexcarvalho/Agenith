"""Tests for project switcher (User Story 4)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

from agenith.projects.application.project_switcher import ProjectSwitcher
from agenith.projects.domain.entities import Project, ProjectVisibility
from agenith.projects.infrastructure.repository import ProjectRepository


class TestProjectSwitcher:
    """Tests for ProjectSwitcher application service (T052)."""

    def test_switcher_lists_only_membership_projects(self):
        """Test T052: GET /projects/switcher lists only caller's ProjectMembership projects.

        Excludes WORKSPACE-visibility projects the caller can only see listed.
        """
        user_id = uuid.uuid4()

        # Project 1: user is a member
        project1 = Project(
            id=uuid.uuid4(),
            workspace_id=uuid.uuid4(),
            name="Project 1",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        # Project 2: user is a member (even if WORKSPACE visibility)
        project2 = Project(
            id=uuid.uuid4(),
            workspace_id=project1.workspace_id,
            name="Project 2",
            visibility=ProjectVisibility.WORKSPACE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.list_for_member.return_value = [project1, project2]

        service = ProjectSwitcher(mock_project_repo)
        results = service.execute(user_id=user_id)

        # Both should appear (membership-scoped, not listing-scoped)
        assert len(results) == 2
        assert results[0].name == "Project 1"
        assert results[1].name == "Project 2"
        mock_project_repo.list_for_member.assert_called_once_with(user_id, include_archived=False)

    def test_switcher_empty_for_user_with_no_projects(self):
        """Test: switcher returns empty list for user with no projects."""
        user_id = uuid.uuid4()

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.list_for_member.return_value = []

        service = ProjectSwitcher(mock_project_repo)
        results = service.execute(user_id=user_id)

        assert len(results) == 0
