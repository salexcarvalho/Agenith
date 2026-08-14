"""Tests for archive workspace endpoint (User Story 2)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from agenith.workspaces.application.archive_workspace import ArchiveWorkspace
from agenith.workspaces.domain.entities import Workspace
from agenith.workspaces.domain.errors import WorkspaceHasActiveProjects, WorkspaceNotFound
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class TestArchiveWorkspace:
    """Tests for ArchiveWorkspace application service (T043-T045)."""

    def test_archive_workspace_with_zero_projects(self):
        """Test T043: archive Workspace with zero Projects → 200."""
        workspace_id = uuid.uuid4()

        original_ws = Workspace(
            id=workspace_id,
            organization_id=uuid.uuid4(),
            name="Test Workspace",
            is_default=False,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        now = datetime.now(UTC)
        archived_ws = Workspace(
            id=workspace_id,
            organization_id=original_ws.organization_id,
            name=original_ws.name,
            is_default=False,
            archived_at=now,
            created_by=original_ws.created_by,
            created_at=original_ws.created_at,
            updated_at=now,
        )

        mock_ws_repo = MagicMock(spec=WorkspaceRepository)
        mock_ws_repo.get_by_id.return_value = original_ws
        mock_ws_repo.count_active_projects.return_value = 0
        mock_ws_repo.update.return_value = archived_ws

        service = ArchiveWorkspace(mock_ws_repo)
        result = service.execute(workspace_id=workspace_id)

        assert result.archived_at is not None
        assert not result.is_active()
        assert mock_ws_repo.update.called

    def test_archive_workspace_with_active_projects_blocked(self):
        """Test T044: archive Workspace with ≥1 active Project → 409."""
        workspace_id = uuid.uuid4()

        original_ws = Workspace(
            id=workspace_id,
            organization_id=uuid.uuid4(),
            name="Test Workspace",
            is_default=False,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_ws_repo = MagicMock(spec=WorkspaceRepository)
        mock_ws_repo.get_by_id.return_value = original_ws
        mock_ws_repo.count_active_projects.return_value = 3  # 3 active projects

        service = ArchiveWorkspace(mock_ws_repo)

        with pytest.raises(WorkspaceHasActiveProjects) as exc_info:
            service.execute(workspace_id=workspace_id)

        assert exc_info.value.active_project_count == 3
        assert not mock_ws_repo.update.called  # No update should be called

    def test_archive_default_workspace_same_rule(self):
        """Test T045: archiving default Workspace follows identical block rule."""
        workspace_id = uuid.uuid4()

        default_ws = Workspace(
            id=workspace_id,
            organization_id=uuid.uuid4(),
            name="Default",
            is_default=True,  # This is the default workspace
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_ws_repo = MagicMock(spec=WorkspaceRepository)
        mock_ws_repo.get_by_id.return_value = default_ws
        mock_ws_repo.count_active_projects.return_value = 1  # Has active projects

        service = ArchiveWorkspace(mock_ws_repo)

        # Should still raise block error (no special case for default workspace)
        with pytest.raises(WorkspaceHasActiveProjects):
            service.execute(workspace_id=workspace_id)

    def test_archive_nonexistent_workspace_raises_not_found(self):
        """Test: archive nonexistent workspace → raises WorkspaceNotFound."""
        workspace_id = uuid.uuid4()

        mock_ws_repo = MagicMock(spec=WorkspaceRepository)
        mock_ws_repo.get_by_id.return_value = None

        service = ArchiveWorkspace(mock_ws_repo)

        with pytest.raises(WorkspaceNotFound):
            service.execute(workspace_id=workspace_id)
