"""Tests for create project endpoint (User Story 3)."""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.application.create_project import CreateProject
from agenith.projects.domain.entities import ProjectVisibility
from agenith.projects.domain.errors import InvalidVisibility
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class TestCreateProject:
    """Tests for CreateProject application service (T028-T035)."""

    def test_create_project_with_private_visibility(self):
        """Test T028: create Project with PRIVATE visibility → 201, ProjectMembership created."""
        user_id = uuid.uuid4()
        workspace_id = uuid.uuid4()
        project_id = uuid.uuid4()

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_membership_repo = MagicMock(spec=MembershipRepository)
        mock_workspace_repo = MagicMock(spec=WorkspaceRepository)

        from agenith.projects.domain.entities import Project

        result_project = Project(
            id=project_id,
            workspace_id=workspace_id,
            name="Private Project",
            visibility=ProjectVisibility.PRIVATE,
            archived_at=None,
            created_by=user_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_project_repo.create.return_value = result_project

        service = CreateProject(mock_project_repo, mock_membership_repo, mock_workspace_repo)
        result = service.execute(
            user_id=user_id,
            workspace_id=workspace_id,
            name="Private Project",
            visibility="PRIVATE",
        )

        assert result.id == project_id
        assert result.visibility == ProjectVisibility.PRIVATE
        assert mock_project_repo.create.called
        assert mock_membership_repo.create_project_membership.called

    def test_create_project_with_workspace_visibility(self):
        """Test T029: create Project with WORKSPACE visibility."""
        user_id = uuid.uuid4()
        workspace_id = uuid.uuid4()
        project_id = uuid.uuid4()

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_membership_repo = MagicMock(spec=MembershipRepository)
        mock_workspace_repo = MagicMock(spec=WorkspaceRepository)

        from agenith.projects.domain.entities import Project

        result_project = Project(
            id=project_id,
            workspace_id=workspace_id,
            name="Workspace Project",
            visibility=ProjectVisibility.WORKSPACE,
            archived_at=None,
            created_by=user_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_project_repo.create.return_value = result_project

        service = CreateProject(mock_project_repo, mock_membership_repo, mock_workspace_repo)
        result = service.execute(
            user_id=user_id,
            workspace_id=workspace_id,
            name="Workspace Project",
            visibility="WORKSPACE",
        )

        assert result.visibility == ProjectVisibility.WORKSPACE

    def test_create_project_invalid_visibility(self):
        """Test T035: invalid visibility value on create → 422."""
        user_id = uuid.uuid4()
        workspace_id = uuid.uuid4()

        mock_project_repo = MagicMock(spec=ProjectRepository)
        mock_membership_repo = MagicMock(spec=MembershipRepository)
        mock_workspace_repo = MagicMock(spec=WorkspaceRepository)

        service = CreateProject(mock_project_repo, mock_membership_repo, mock_workspace_repo)

        with pytest.raises(InvalidVisibility):
            service.execute(
                user_id=user_id,
                workspace_id=workspace_id,
                name="Test",
                visibility="INVALID",
            )
