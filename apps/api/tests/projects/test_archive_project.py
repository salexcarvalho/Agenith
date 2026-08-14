"""Tests for archive project endpoint (User Story 3)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from agenith.projects.application.archive_project import ArchiveProject
from agenith.projects.domain.entities import Project, ProjectVisibility
from agenith.projects.domain.errors import ProjectNotFound
from agenith.projects.infrastructure.repository import ProjectRepository


class TestArchiveProject:
    """Tests for ArchiveProject application service (T031)."""

    def test_archive_project(self):
        """Test T031: archive a Project → 200, excluded from active views."""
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

        now = datetime.now(UTC)
        archived_project = Project(
            id=project_id,
            workspace_id=original_project.workspace_id,
            name=original_project.name,
            visibility=original_project.visibility,
            archived_at=now,
            created_by=original_project.created_by,
            created_at=original_project.created_at,
            updated_at=now,
        )

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.get_by_id.return_value = original_project
        mock_project_repo.update.return_value = archived_project

        service = ArchiveProject(mock_project_repo)
        result = service.execute(project_id=project_id)

        assert result.archived_at is not None
        assert not result.is_active()
        assert mock_project_repo.update.called

    def test_archive_nonexistent_project_raises_not_found(self):
        """Test: archive nonexistent project → raises ProjectNotFound."""
        project_id = uuid.uuid4()

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_project_repo.get_by_id.return_value = None

        service = ArchiveProject(mock_project_repo)

        with pytest.raises(ProjectNotFound):
            service.execute(project_id=project_id)
