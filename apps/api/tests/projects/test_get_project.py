"""Integration tests for `GET /projects/{project_id}` (feature 003, T029/T032).

The route was specified in tasks.md and quickstart.md but never implemented — the visibility
tests covered the listing service with mocks instead, so the gap survived. Mobile (019) worked
around it by filtering the workspace listing client-side. These tests exercise the real router.
"""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient

from tests.tenancy_conftest_shared import register_and_login


def _bootstrap(client: TestClient, sent_emails: list[dict], email: str) -> tuple[str, str]:
    register_and_login(client, sent_emails, email)
    org = client.post("/organizations", json={"name": "Org"}).json()
    workspaces = client.get("/workspaces", params={"organization_id": org["id"]}).json()
    return org["id"], workspaces[0]["id"]


class TestGetProject:
    def test_member_reads_own_project(self, client: TestClient, sent_emails: list[dict]) -> None:
        owner = TestClient(client.app, base_url="https://testserver")
        _org_id, workspace_id = _bootstrap(owner, sent_emails, "getproj-owner@example.com")
        created = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Readable", "visibility": "PRIVATE"},
        ).json()

        response = owner.get(f"/projects/{created['id']}")

        assert response.status_code == 200, response.json()
        body = response.json()
        assert body["id"] == created["id"]
        assert body["name"] == "Readable"
        assert body["workspace_id"] == workspace_id
        assert body["is_member"] is True

    def test_workspace_visible_project_is_listing_only_for_non_members(
        self, client: TestClient, sent_emails: list[dict]
    ) -> None:
        """FR-012: appearing in the workspace listing does not grant content access."""
        owner = TestClient(client.app, base_url="https://testserver")
        _org_id, workspace_id = _bootstrap(owner, sent_emails, "getproj-owner2@example.com")
        created = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Shared", "visibility": "WORKSPACE"},
        ).json()

        outsider = TestClient(client.app, base_url="https://testserver")
        register_and_login(outsider, sent_emails, "getproj-outsider@example.com")

        assert outsider.get(f"/projects/{created['id']}").status_code == 404

    def test_unrelated_user_gets_the_same_404_as_a_missing_project(
        self, client: TestClient, sent_emails: list[dict]
    ) -> None:
        """FR-016: the response must not distinguish 'not yours' from 'does not exist'."""
        owner = TestClient(client.app, base_url="https://testserver")
        _org_id, workspace_id = _bootstrap(owner, sent_emails, "getproj-owner3@example.com")
        created = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Private", "visibility": "PRIVATE"},
        ).json()

        stranger = TestClient(client.app, base_url="https://testserver")
        register_and_login(stranger, sent_emails, "getproj-stranger@example.com")

        existing = stranger.get(f"/projects/{created['id']}")
        missing = stranger.get(f"/projects/{uuid.uuid4()}")

        assert existing.status_code == missing.status_code == 404
        assert existing.json() == missing.json()

    def test_requires_authentication(self, client: TestClient, sent_emails: list[dict]) -> None:
        owner = TestClient(client.app, base_url="https://testserver")
        _org_id, workspace_id = _bootstrap(owner, sent_emails, "getproj-owner4@example.com")
        created = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Private", "visibility": "PRIVATE"},
        ).json()

        anonymous = TestClient(client.app, base_url="https://testserver")
        assert anonymous.get(f"/projects/{created['id']}").status_code == 401

    def test_literal_subpaths_still_resolve(self, client: TestClient, sent_emails: list[dict]) -> None:
        """`/projects/switcher` and `/projects/home` must not be captured by `/{project_id}`."""
        owner = TestClient(client.app, base_url="https://testserver")
        _bootstrap(owner, sent_emails, "getproj-owner5@example.com")

        assert owner.get("/projects/switcher").status_code == 200
        assert owner.get("/projects/home").status_code == 200
