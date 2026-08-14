"""Tests for list organizations endpoint (User Story 1)."""

import uuid
from datetime import UTC, datetime

from agenith.organizations.application.list_organizations import ListOrganizations
from agenith.organizations.domain.entities import Organization
from agenith.organizations.infrastructure.repository import OrganizationRepository


class TestListOrganizations:
    """Tests for ListOrganizations application service."""

    def test_list_organizations_for_user_with_membership(self):
        """Test T024: GET /organizations lists only caller's organizations."""
        from unittest.mock import MagicMock

        user_id = uuid.uuid4()
        org_id1 = uuid.uuid4()
        org_id2 = uuid.uuid4()

        org1 = Organization(
            id=org_id1,
            name="Org 1",
            created_by=user_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        org2 = Organization(
            id=org_id2,
            name="Org 2",
            created_by=user_id,
            created_at=datetime.now(UTC),
            updated_at=datetime.now(UTC),
        )

        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_org_repo.list_for_user.return_value = [org1, org2]

        service = ListOrganizations(mock_org_repo)
        result = service.execute(user_id=user_id)

        # Verify
        assert len(result) == 2
        assert result[0].name == "Org 1"
        assert result[1].name == "Org 2"
        mock_org_repo.list_for_user.assert_called_once_with(user_id)

    def test_list_organizations_empty_when_no_membership(self):
        """Test list returns empty for user with no organization memberships."""
        from unittest.mock import MagicMock

        user_id = uuid.uuid4()

        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_org_repo.list_for_user.return_value = []

        service = ListOrganizations(mock_org_repo)
        result = service.execute(user_id=user_id)

        # Verify
        assert len(result) == 0
        mock_org_repo.list_for_user.assert_called_once_with(user_id)
