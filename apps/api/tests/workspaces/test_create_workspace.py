"""Tests for create workspace endpoint (User Story 2)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

from agenith.workspaces.application.create_workspace import CreateWorkspace
from agenith.workspaces.domain.entities import Workspace
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class TestCreateWorkspace:
    """Tests for CreateWorkspace application service (T041)."""

    def test_create_workspace_under_owned_organization(self):
        """Test T041: create Workspace under an owned Organization → 201."""
        user_id = uuid.uuid4()
        org_id = uuid.uuid4()
        workspace_id = uuid.uuid4()

        result_ws = Workspace(
            id=workspace_id,
            organization_id=org_id,
            name="New Workspace",
            is_default=False,
            archived_at=None,
            created_by=user_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_ws_repo = MagicMock(spec=WorkspaceRepository)
        mock_ws_repo.create.return_value = result_ws

        service = CreateWorkspace(mock_ws_repo)
        result = service.execute(organization_id=org_id, user_id=user_id, name="New Workspace")

        assert result.name == "New Workspace"
        assert result.organization_id == org_id
        assert result.is_default is False
        assert mock_ws_repo.create.called
