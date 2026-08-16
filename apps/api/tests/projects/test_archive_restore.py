"""Integration tests for archive/restore + audit + include_archived (feature 027)."""
from __future__ import annotations

from fastapi.testclient import TestClient

from tests.tenancy_conftest_shared import register_and_login, seed_project_membership, user_id_of


def _bootstrap_project(client: TestClient, sent_emails: list[dict], email: str, suffix: str):
    register_and_login(client, sent_emails, email)
    org = client.post("/organizations", json={"name": f"Org-{suffix}"}).json()
    workspace = client.get("/workspaces", params={"organization_id": org["id"]}).json()[0]
    project = client.post(
        "/projects", json={"workspace_id": workspace["id"], "name": f"P-{suffix}", "visibility": "PRIVATE"}
    ).json()
    return org["id"], workspace["id"], project["id"]


class TestArchiveRestore:
    def test_archive_is_audited_and_hidden_by_default(self, client: TestClient, sent_emails: list[dict]):
        _org_id, workspace_id, project_id = _bootstrap_project(client, sent_emails, "archiver@example.com", "a")

        archive_response = client.post(f"/projects/{project_id}/archive")
        assert archive_response.status_code == 200
        assert archive_response.json()["archived_at"] is not None

        default_listing = client.get(f"/projects/workspaces/{workspace_id}/projects").json()
        assert all(p["id"] != project_id for p in default_listing)

        events = client.get(
            "/authorization-audit-events", params={"organization_id": _org_id}
        ).json()["events"]
        assert any(e["event_type"] == "project_archived" for e in events)

    def test_include_archived_returns_it_and_restore_brings_it_back(
        self, client: TestClient, sent_emails: list[dict]
    ):
        org_id, workspace_id, project_id = _bootstrap_project(client, sent_emails, "restorer@example.com", "b")
        client.post(f"/projects/{project_id}/archive")

        archived_listing = client.get(
            f"/projects/workspaces/{workspace_id}/projects", params={"include_archived": "true"}
        ).json()
        archived_entry = next(p for p in archived_listing if p["id"] == project_id)
        assert archived_entry["archived_at"] is not None

        restore_response = client.post(f"/projects/{project_id}/unarchive")
        assert restore_response.status_code == 200
        assert restore_response.json()["archived_at"] is None

        default_listing = client.get(f"/projects/workspaces/{workspace_id}/projects").json()
        assert any(p["id"] == project_id for p in default_listing)

        switcher = client.get("/projects/switcher").json()
        assert any(p["id"] == project_id for p in switcher)

        events = client.get(
            "/authorization-audit-events", params={"organization_id": org_id}
        ).json()["events"]
        assert any(e["event_type"] == "project_restored" for e in events)

    def test_restore_forbidden_for_non_project_manager(self, client: TestClient, sent_emails: list[dict]):
        _org_id, _workspace_id, project_id = _bootstrap_project(client, sent_emails, "pm@example.com", "c")
        client.post(f"/projects/{project_id}/archive")

        other = TestClient(client.app, base_url="https://testserver")
        register_and_login(other, sent_emails, "member-c@example.com")
        other_id = user_id_of(other)
        seed_project_membership(other_id, project_id, "MEMBER")

        forbidden = other.post(f"/projects/{project_id}/unarchive")
        assert forbidden.status_code == 403
