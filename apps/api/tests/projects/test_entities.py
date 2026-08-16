"""Unit tests for Project domain entities."""

import uuid
from datetime import UTC, datetime

import pytest

from agenith.projects.domain.entities import Project, ProjectVisibility


class TestProjectVisibility:
    """Tests for ProjectVisibility enum."""

    def test_project_visibility_values(self):
        """Test that ProjectVisibility has the correct values."""
        assert ProjectVisibility.PRIVATE.value == "PRIVATE"
        assert ProjectVisibility.WORKSPACE.value == "WORKSPACE"

    def test_project_visibility_enumeration(self):
        """Test that ProjectVisibility has exactly 2 values."""
        assert len(list(ProjectVisibility)) == 2


class TestProject:
    """Tests for the Project entity."""

    def test_project_creation_with_private_visibility(self):
        """Test creating a Project entity with PRIVATE visibility."""
        project_id = uuid.uuid4()
        workspace_id = uuid.uuid4()
        creator_id = uuid.uuid4()
        now = datetime.now(UTC)

        project = Project(
            id=project_id,
            workspace_id=workspace_id,
            name="Private Project",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=creator_id,
            created_at=now,
            updated_at=now,
        )

        assert project.id == project_id
        assert project.workspace_id == workspace_id
        assert project.name == "Private Project"
        assert project.visibility == ProjectVisibility.PRIVATE
        assert project.archived_at is None
        assert project.created_by == creator_id
        assert project.is_active() is True

    def test_project_creation_with_workspace_visibility(self):
        """Test creating a Project entity with WORKSPACE visibility."""
        project = Project(
            id=uuid.uuid4(),
            workspace_id=uuid.uuid4(),
            name="Workspace Project",
            visibility=ProjectVisibility.WORKSPACE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        assert project.visibility == ProjectVisibility.WORKSPACE

    def test_project_is_frozen(self):
        """Test that Project is immutable (frozen dataclass)."""
        project = Project(
            id=uuid.uuid4(),
            workspace_id=uuid.uuid4(),
            name="Test Project",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        with pytest.raises(AttributeError):
            project.name = "New Name"

    def test_project_is_active_when_not_archived(self):
        """Test is_active returns True when archived_at is None."""
        project = Project(
            id=uuid.uuid4(),
            workspace_id=uuid.uuid4(),
            name="Active Project",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        assert project.is_active() is True

    def test_project_is_inactive_when_archived(self):
        """Test is_active returns False when archived_at is set."""
        project = Project(
            id=uuid.uuid4(),
            workspace_id=uuid.uuid4(),
            name="Archived Project",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=datetime.now(UTC),
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        assert project.is_active() is False
