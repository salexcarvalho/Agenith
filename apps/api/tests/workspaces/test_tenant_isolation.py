"""Integration tests for workspace tenant isolation (User Story 2).

Exercises the real FastAPI router layer (TestClient) — the layer where an authorization
check can be silently skipped in a route handler.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.tenancy_conftest_shared import register_and_login


class TestWorkspaceTenantIsolation:
    """T046: cross-org access denial on Workspace create/update/archive."""

    def test_create_workspace_requires_organization_membership(
        self, client: TestClient, sent_emails: list[dict]
    ):
        """T046: create Workspace under an Organization the caller has no
        OrganizationMembership for → 404, nothing created."""
        owner = TestClient(client.app, base_url="https://testserver")
        register_and_login(owner, sent_emails, "wsowner1@example.com")
        org = owner.post("/organizations", json={"name": "Org"}).json()

        stranger = TestClient(client.app, base_url="https://testserver")
        register_and_login(stranger, sent_emails, "wsstranger1@example.com")

        response = stranger.post(
            "/workspaces", json={"organization_id": org["id"], "name": "Should Not Exist"}
        )
        assert response.status_code == 404

    def test_update_workspace_denied_for_non_member(
        self, client: TestClient, sent_emails: list[dict]
    ):
        owner = TestClient(client.app, base_url="https://testserver")
        register_and_login(owner, sent_emails, "wsowner2@example.com")
        org = owner.post("/organizations", json={"name": "Org"}).json()
        workspaces = owner.get("/workspaces", params={"organization_id": org["id"]}).json()
        workspace_id = workspaces[0]["id"]

        stranger = TestClient(client.app, base_url="https://testserver")
        register_and_login(stranger, sent_emails, "wsstranger2@example.com")

        response = stranger.patch(f"/workspaces/{workspace_id}", json={"name": "Hacked"})
        assert response.status_code == 404

    def test_archive_workspace_denied_for_non_member(
        self, client: TestClient, sent_emails: list[dict]
    ):
        owner = TestClient(client.app, base_url="https://testserver")
        register_and_login(owner, sent_emails, "wsowner3@example.com")
        org = owner.post("/organizations", json={"name": "Org"}).json()
        workspaces = owner.get("/workspaces", params={"organization_id": org["id"]}).json()
        workspace_id = workspaces[0]["id"]

        stranger = TestClient(client.app, base_url="https://testserver")
        register_and_login(stranger, sent_emails, "wsstranger3@example.com")

        response = stranger.post(f"/workspaces/{workspace_id}/archive")
        assert response.status_code == 404

    def test_authorized_owner_can_update_and_archive_own_workspace(
        self, client: TestClient, sent_emails: list[dict]
    ):
        """Positive-path control: legitimate owner's update/archive still works."""
        owner = TestClient(client.app, base_url="https://testserver")
        register_and_login(owner, sent_emails, "wsowner4@example.com")
        org = owner.post("/organizations", json={"name": "Org"}).json()

        created = owner.post(
            "/workspaces", json={"organization_id": org["id"], "name": "Second WS"}
        )
        assert created.status_code == 201
        workspace_id = created.json()["id"]

        update = owner.patch(f"/workspaces/{workspace_id}", json={"name": "Renamed"})
        assert update.status_code == 200
        assert update.json()["name"] == "Renamed"

        archive = owner.post(f"/workspaces/{workspace_id}/archive")
        assert archive.status_code == 200
