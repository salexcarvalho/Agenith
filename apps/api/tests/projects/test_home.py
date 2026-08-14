"""Tests for home aggregation (User Story 4)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

from agenith.projects.application.home_aggregation import HomeAggregationService
from agenith.projects.domain.entities import Project, ProjectVisibility
from agenith.projects.infrastructure.repository import ProjectRepository


class TestHomeAggregation:
    """Tests for HomeAggregationService (T053, T054)."""

    def test_home_zero_projects_empty_state(self):
        """Test T053: GET /home for user with zero Projects → has_zero_projects: true."""
        user_id = uuid.uuid4()

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.list_for_member.return_value = []

        service = HomeAggregationService(mock_project_repo)
        result = service.execute(user_id=user_id)

        assert result.has_zero_projects is True
        assert len(result.projects) == 0

    def test_home_multiple_projects(self):
        """Test T054: GET /home for user with N Projects → exactly N Projects returned."""
        user_id = uuid.uuid4()
        workspace_id1 = uuid.uuid4()
        workspace_id2 = uuid.uuid4()

        # Create projects across different workspaces
        project1 = Project(
            id=uuid.uuid4(),
            workspace_id=workspace_id1,
            name="Project 1",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        project2 = Project(
            id=uuid.uuid4(),
            workspace_id=workspace_id1,
            name="Project 2",
            visibility=ProjectVisibility.WORKSPACE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        project3 = Project(
            id=uuid.uuid4(),
            workspace_id=workspace_id2,
            name="Project 3",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.list_for_member.return_value = [project1, project2, project3]

        service = HomeAggregationService(mock_project_repo)
        result = service.execute(user_id=user_id)

        # Should have exactly 3 projects
        assert result.has_zero_projects is False
        assert len(result.projects) == 3
        assert result.projects[0].name == "Project 1"
        assert result.projects[1].name == "Project 2"
        assert result.projects[2].name == "Project 3"
