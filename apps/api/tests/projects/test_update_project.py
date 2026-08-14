"""Tests for update project endpoint (User Story 3)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from agenith.projects.application.update_project import UpdateProject
from agenith.projects.domain.entities import Project, ProjectVisibility
from agenith.projects.domain.errors import ProjectNotFound
from agenith.projects.infrastructure.repository import ProjectRepository


class TestUpdateProject:
    """Tests for UpdateProject application service (T030)."""

    def test_update_project_rename(self):
        """Test T030: rename an existing Project → 200, new name persisted."""
        project_id = uuid.uuid4()

        original_project = Project(
            id=project_id,
            workspace_id=uuid.uuid4(),
            name="Old Name",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        updated_project = Project(
            id=project_id,
            workspace_id=original_project.workspace_id,
            name="New Name",
            visibility=original_project.visibility,
            archived_at=None,
            created_by=original_project.created_by,
            created_at=original_project.created_at,
            updated_at=datetime.now(UTC),
        )

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.get_by_id.return_value = original_project
        mock_project_repo.update.return_value = updated_project

        service = UpdateProject(mock_project_repo)
        result = service.execute(project_id=project_id, name="New Name")

        assert result.name == "New Name"
        assert mock_project_repo.update.called

    def test_update_project_visibility(self):
        """Test T030: change visibility of an existing Project."""
        project_id = uuid.uuid4()

        original_project = Project(
            id=project_id,
            workspace_id=uuid.uuid4(),
            name="Test Project",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        updated_project = Project(
            id=project_id,
            workspace_id=original_project.workspace_id,
            name=original_project.name,
            visibility=ProjectVisibility.WORKSPACE,
            archived_at=None,
            created_by=original_project.created_by,
            created_at=original_project.created_at,
            updated_at=datetime.now(UTC),
        )

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.get_by_id.return_value = original_project
        mock_project_repo.update.return_value = updated_project

        service = UpdateProject(mock_project_repo)
        result = service.execute(project_id=project_id, visibility="WORKSPACE")

        assert result.visibility == ProjectVisibility.WORKSPACE

    def test_update_nonexistent_project_raises_not_found(self):
        """Test: update nonexistent project → raises ProjectNotFound."""
        project_id = uuid.uuid4()

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.get_by_id.return_value = None

        service = UpdateProject(mock_project_repo)

        with pytest.raises(ProjectNotFound):
            service.execute(project_id=project_id, name="New Name")
