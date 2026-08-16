"""Integration tests for tenant isolation on projects (User Story 3).

Exercises the real FastAPI router layer (TestClient), not mocked application services —
this is the layer where an authorization check can be silently skipped in a route handler
even when the application service itself is correct.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from tests.tenancy_conftest_shared import register_and_login, seed_project_membership, user_id_of


def _bootstrap_org_and_workspace(client: TestClient, sent_emails: list[dict], email: str) -> tuple[str, str]:
    register_and_login(client, sent_emails, email)
    org = client.post("/organizations", json={"name": "Org"}).json()
    workspaces = client.get("/workspaces", params={"organization_id": org["id"]}).json()
    return org["id"], workspaces[0]["id"]


class TestProjectTenantIsolation:
    """T032, T033, T034: negative-path cross-tenant/non-member access denial."""

    def test_private_project_non_member_denied_read(self, client: TestClient, sent_emails: list[dict]):
        """T032: Org/Workspace member without ProjectMembership → 404 reading a PRIVATE project."""
        owner = TestClient(client.app, base_url="https://testserver")
        _org_id, workspace_id = _bootstrap_org_and_workspace(owner, sent_emails, "owner1@example.com")

        created = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Private", "visibility": "PRIVATE"},
        ).json()

        outsider = TestClient(client.app, base_url="https://testserver")
        register_and_login(outsider, sent_emails, "outsider1@example.com")

        listing = outsider.get(f"/projects/workspaces/{workspace_id}/projects")
        assert listing.status_code == 404

        update = outsider.patch(f"/projects/{created['id']}", json={"name": "Hacked"})
        assert update.status_code == 404

        archive = outsider.post(f"/projects/{created['id']}/archive")
        assert archive.status_code == 404

    def test_cross_org_access_denied_on_every_path(self, client: TestClient, sent_emails: list[dict]):
        """T033: user with zero relationship to an Organization → 404 (never 403) on every
        Project/Workspace read and write under it, including update and archive."""
        owner = TestClient(client.app, base_url="https://testserver")
        org_id, workspace_id = _bootstrap_org_and_workspace(owner, sent_emails, "owner2@example.com")

        project = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Workspace-Visible", "visibility": "WORKSPACE"},
        ).json()

        stranger = TestClient(client.app, base_url="https://testserver")
        register_and_login(stranger, sent_emails, "stranger2@example.com")

        assert stranger.get("/workspaces", params={"organization_id": org_id}).status_code == 404
        assert stranger.get(f"/projects/workspaces/{workspace_id}/projects").status_code == 404
        assert stranger.patch(f"/workspaces/{workspace_id}", json={"name": "Hacked"}).status_code == 404
        assert stranger.post(f"/workspaces/{workspace_id}/archive").status_code == 404
        assert stranger.patch(f"/projects/{project['id']}", json={"name": "Hacked"}).status_code == 404
        assert stranger.post(f"/projects/{project['id']}/archive").status_code == 404

    def test_create_project_requires_workspace_membership(
        self, client: TestClient, sent_emails: list[dict]
    ):
        """T034: creating a Project under a Workspace the caller has no Organization
        membership for → 404, no Project created."""
        owner = TestClient(client.app, base_url="https://testserver")
        _, workspace_id = _bootstrap_org_and_workspace(owner, sent_emails, "owner3@example.com")

        stranger = TestClient(client.app, base_url="https://testserver")
        register_and_login(stranger, sent_emails, "stranger3@example.com")

        response = stranger.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Should Not Exist", "visibility": "PRIVATE"},
        )
        assert response.status_code == 404

    def test_authorized_owner_can_update_and_archive_own_project(
        self, client: TestClient, sent_emails: list[dict]
    ):
        """Positive-path control: the legitimate owner's update/archive of their own
        Project still works after the IDOR fix (no over-correction to deny everyone)."""
        owner = TestClient(client.app, base_url="https://testserver")
        _, workspace_id = _bootstrap_org_and_workspace(owner, sent_emails, "owner4@example.com")

        project = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Mine", "visibility": "PRIVATE"},
        ).json()

        update = owner.patch(f"/projects/{project['id']}", json={"name": "Renamed"})
        assert update.status_code == 200
        assert update.json()["name"] == "Renamed"

        archive = owner.post(f"/projects/{project['id']}/archive")
        assert archive.status_code == 200

    def test_project_member_without_manager_role_cannot_update_or_archive(
        self, client: TestClient, sent_emails: list[dict]
    ):
        """Feature 004 tightening: a ProjectMembership alone (role MEMBER, not
        PROJECT_MANAGER) is not sufficient to update/archive — only org membership was
        checked pre-004 (found by an automated security scan); now the capability is
        real (PROJECT_MANAGER-gated), matching every other project-mutating route."""
        owner = TestClient(client.app, base_url="https://testserver")
        _, workspace_id = _bootstrap_org_and_workspace(owner, sent_emails, "owner5@example.com")

        project = owner.post(
            "/projects",
            json={"workspace_id": workspace_id, "name": "Theirs", "visibility": "WORKSPACE"},
        ).json()

        member = TestClient(client.app, base_url="https://testserver")
        register_and_login(member, sent_emails, "member5@example.com")
        member_id = user_id_of(member)
        seed_project_membership(member_id, project["id"], "MEMBER")

        update = member.patch(f"/projects/{project['id']}", json={"name": "Hacked"})
        assert update.status_code == 403

        archive = member.post(f"/projects/{project['id']}/archive")
        assert archive.status_code == 403
