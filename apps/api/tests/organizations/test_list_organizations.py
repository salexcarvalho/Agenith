"""Tests for the list-organizations endpoint (User Story 1).

The listing carries the caller's membership role (contracts/tenancy-api.md). It used to return
only `{id, name}`, which meant a client had no way to tell an OWNER from a MEMBER without a
second request per organization — the gap surfaced when running 003's quickstart end to end.
"""

import uuid
from datetime import UTC, datetime
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from agenith.organizations.application.list_organizations import ListOrganizations
from agenith.organizations.domain.entities import Organization
from agenith.organizations.infrastructure.repository import OrganizationRepository
from tests.tenancy_conftest_shared import register_and_login


def _organization(name: str, user_id: uuid.UUID) -> Organization:
    return Organization(
        id=uuid.uuid4(),
        name=name,
        created_by=user_id,
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )


class TestListOrganizations:
    def test_list_organizations_for_user_with_membership(self):
        """T024: lists only the caller's organizations, each with the caller's role."""
        user_id = uuid.uuid4()
        org1, org2 = _organization("Org 1", user_id), _organization("Org 2", user_id)

        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_org_repo.list_for_user_with_role.return_value = [(org1, "OWNER"), (org2, "MEMBER")]

        result = ListOrganizations(mock_org_repo).execute(user_id=user_id)

        assert [(org.name, role) for org, role in result] == [("Org 1", "OWNER"), ("Org 2", "MEMBER")]
        mock_org_repo.list_for_user_with_role.assert_called_once_with(user_id)

    def test_list_organizations_empty_when_no_membership(self):
        user_id = uuid.uuid4()
        mock_org_repo = MagicMock(spec=OrganizationRepository)
        mock_org_repo.list_for_user_with_role.return_value = []

        assert ListOrganizations(mock_org_repo).execute(user_id=user_id) == []
        mock_org_repo.list_for_user_with_role.assert_called_once_with(user_id)


class TestListOrganizationsEndpoint:
    """Router-level coverage: the mock-only tests above cannot catch a missing response field."""

    def test_creator_is_listed_as_owner(self, client: TestClient, sent_emails: list[dict]) -> None:
        owner = TestClient(client.app, base_url="https://testserver")
        register_and_login(owner, sent_emails, "orglist-owner@example.com")
        created = owner.post("/organizations", json={"name": "Listed Org"}).json()

        response = owner.get("/organizations")

        assert response.status_code == 200
        entry = next(item for item in response.json() if item["id"] == created["id"])
        assert entry["name"] == "Listed Org"
        assert entry["role"] == "OWNER"

    def test_listing_is_membership_scoped(self, client: TestClient, sent_emails: list[dict]) -> None:
        owner = TestClient(client.app, base_url="https://testserver")
        register_and_login(owner, sent_emails, "orglist-owner2@example.com")
        created = owner.post("/organizations", json={"name": "Private Org"}).json()

        stranger = TestClient(client.app, base_url="https://testserver")
        register_and_login(stranger, sent_emails, "orglist-stranger@example.com")

        assert all(item["id"] != created["id"] for item in stranger.get("/organizations").json())
