"""Unit tests for Workspace domain entities."""

import uuid
from datetime import UTC, datetime

import pytest

from agenith.workspaces.domain.entities import Workspace
from agenith.workspaces.domain.errors import WorkspaceHasActiveProjects


class TestWorkspace:
    """Tests for the Workspace entity."""

    def test_workspace_creation(self):
        """Test creating a Workspace entity."""
        workspace_id = uuid.uuid4()
        org_id = uuid.uuid4()
        creator_id = uuid.uuid4()
        now = datetime.now(UTC)

        ws = Workspace(
            id=workspace_id,
            organization_id=org_id,
            name="Test Workspace",
            is_default=False,
            archived_at=None,
            created_by=creator_id,
            created_at=now,
            updated_at=now,
        )

        assert ws.id == workspace_id
        assert ws.organization_id == org_id
        assert ws.name == "Test Workspace"
        assert ws.is_default is False
        assert ws.archived_at is None
        assert ws.created_by == creator_id
        assert ws.is_active() is True

    def test_workspace_is_frozen(self):
        """Test that Workspace is immutable (frozen dataclass)."""
        ws = Workspace(
            id=uuid.uuid4(),
            organization_id=uuid.uuid4(),
            name="Test Workspace",
            is_default=False,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        with pytest.raises(AttributeError):
            ws.name = "New Name"

    def test_workspace_is_active_when_not_archived(self):
        """Test is_active returns True when archived_at is None."""
        ws = Workspace(
            id=uuid.uuid4(),
            organization_id=uuid.uuid4(),
            name="Active Workspace",
            is_default=False,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        assert ws.is_active() is True

    def test_workspace_is_inactive_when_archived(self):
        """Test is_active returns False when archived_at is set."""
        ws = Workspace(
            id=uuid.uuid4(),
            organization_id=uuid.uuid4(),
            name="Archived Workspace",
            is_default=False,
            archived_at=datetime.now(UTC),
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        assert ws.is_active() is False


class TestWorkspaceHasActiveProjectsError:
    """Tests for WorkspaceHasActiveProjects error."""

    def test_workspace_has_active_projects_error(self):
        """Test WorkspaceHasActiveProjects error includes count."""
        error = WorkspaceHasActiveProjects(active_project_count=3)

        assert error.active_project_count == 3
        assert "3" in str(error)
        assert "active project(s)" in str(error)
