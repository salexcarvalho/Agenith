"""Tests for update workspace endpoint (User Story 2)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from agenith.workspaces.application.update_workspace import UpdateWorkspace
from agenith.workspaces.domain.entities import Workspace
from agenith.workspaces.domain.errors import WorkspaceNotFound
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class TestUpdateWorkspace:
    """Tests for UpdateWorkspace application service (T042)."""

    def test_rename_workspace(self):
        """Test T042: rename an existing Workspace → 200."""
        workspace_id = uuid.uuid4()

        original_ws = Workspace(
            id=workspace_id,
            organization_id=uuid.uuid4(),
            name="Old Name",
            is_default=False,
            archived_at=None,
            created_by=uuid.uuid4(),
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        updated_ws = Workspace(
            id=workspace_id,
            organization_id=original_ws.organization_id,
            name="New Name",
            is_default=False,
            archived_at=None,
            created_by=original_ws.created_by,
            created_at=original_ws.created_at,
            updated_at=datetime.now(UTC),
        )

        mock_ws_repo = MagicMock(spec=WorkspaceRepository)
        mock_ws_repo.get_by_id.return_value = original_ws
        mock_ws_repo.update.return_value = updated_ws

        service = UpdateWorkspace(mock_ws_repo)
        result = service.execute(workspace_id=workspace_id, name="New Name")

        assert result.name == "New Name"
        assert mock_ws_repo.update.called

    def test_update_nonexistent_workspace_raises_not_found(self):
        """Test: update nonexistent workspace → raises WorkspaceNotFound."""
        workspace_id = uuid.uuid4()

        mock_ws_repo = MagicMock(spec=WorkspaceRepository)
        mock_ws_repo.get_by_id.return_value = None

        service = UpdateWorkspace(mock_ws_repo)

        with pytest.raises(WorkspaceNotFound):
            service.execute(workspace_id=workspace_id, name="New Name")
