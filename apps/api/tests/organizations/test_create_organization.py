"""Tests for create organization endpoint (User Story 1)."""

import uuid
from datetime import UTC, datetime

import pytest

from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.organizations.application.create_organization import CreateOrganization
from agenith.organizations.domain.errors import OrganizationNameInvalid
from agenith.organizations.infrastructure.repository import OrganizationRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


@pytest.fixture
def mock_user_id():
    """Return a consistent user ID for tests."""
    return uuid.uuid4()


@pytest.fixture
def mock_session(mock_user_id):
    """Create a mock session."""
    session = SessionEntity(
        id=uuid.uuid4(),
        user_id=mock_user_id,
        created_at=datetime.now(UTC),
        last_used_at=datetime.now(UTC),
        revoked_at=None,
        client_descriptor=None,
    )
    return session


class TestCreateOrganization:
    """Tests for CreateOrganization application service."""

    def test_valid_organization_creation(self, mock_user_id):
        """Test T021: Create Organization → 201, auto-OWNER membership, default Workspace."""
        # Mock repositories to track calls
        from unittest.mock import MagicMock

        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_membership_repo = MagicMock(spec=MembershipRepository)
        mock_workspace_repo = MagicMock(spec=WorkspaceRepository)

        service = CreateOrganization(mock_org_repo, mock_membership_repo, mock_workspace_repo)

        # Execute
        from agenith.organizations.domain.entities import Organization

        org_id = uuid.uuid4()
        result_org = Organization(
            id=org_id,
            name="Test Org",
            created_by=mock_user_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_org_repo.create.return_value = result_org

        result = service.execute(user_id=mock_user_id, name="Test Org")

        # Verify: organization created
        assert result.name == "Test Org"
        assert result.created_by == mock_user_id

        # Verify: create_organization called with correct params
        assert mock_org_repo.create.called
        call_kwargs = mock_org_repo.create.call_args.kwargs
        assert call_kwargs["name"] == "Test Org"
        assert call_kwargs["created_by"] == mock_user_id

        # Verify: membership created with the correct org_id
        assert mock_membership_repo.create_organization_membership.called
        membership_call_kwargs = mock_membership_repo.create_organization_membership.call_args.kwargs
        assert membership_call_kwargs["user_id"] == mock_user_id
        assert membership_call_kwargs["role"].value == "OWNER"

        # Verify: default workspace created
        assert mock_workspace_repo.create.called
        workspace_call_kwargs = mock_workspace_repo.create.call_args.kwargs
        assert workspace_call_kwargs["is_default"] is True
        assert workspace_call_kwargs["name"] == "Default"

    def test_empty_name_rejected(self, mock_user_id):
        """Test T023: empty organization name → 422."""
        from unittest.mock import MagicMock

        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_membership_repo = MagicMock(spec=MembershipRepository)
        mock_workspace_repo = MagicMock(spec=WorkspaceRepository)

        service = CreateOrganization(mock_org_repo, mock_membership_repo, mock_workspace_repo)

        with pytest.raises(OrganizationNameInvalid):
            service.execute(user_id=mock_user_id, name="")

    def test_whitespace_only_name_rejected(self, mock_user_id):
        """Test T023: whitespace-only organization name → 422."""
        from unittest.mock import MagicMock

        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_membership_repo = MagicMock(spec=MembershipRepository)
        mock_workspace_repo = MagicMock(spec=WorkspaceRepository)

        service = CreateOrganization(mock_org_repo, mock_membership_repo, mock_workspace_repo)

        with pytest.raises(OrganizationNameInvalid):
            service.execute(user_id=mock_user_id, name="   ")

    def test_max_length_name_rejected(self, mock_user_id):
        """Test T023: oversized organization name → 422."""
        from unittest.mock import MagicMock

        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_membership_repo = MagicMock(spec=MembershipRepository)
        mock_workspace_repo = MagicMock(spec=WorkspaceRepository)

        service = CreateOrganization(mock_org_repo, mock_membership_repo, mock_workspace_repo)

        long_name = "x" * 256  # Exceeds 255

        with pytest.raises(OrganizationNameInvalid):
            service.execute(user_id=mock_user_id, name=long_name)
