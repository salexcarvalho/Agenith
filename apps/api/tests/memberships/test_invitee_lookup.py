"""Integration tests for email-based invitee lookup (feature 027)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_project_membership,
    user_id_of,
)


def _setup_project(client, sent_emails, suffix: str):
    register_and_login(client, sent_emails, f"lookup-pm-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"LookupCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": f"P-{suffix}", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


class TestInviteeLookup:
    def test_match_found(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "a")
        target = new_client_for(client, sent_emails, "lookup-target-a@example.com")
        target_id = user_id_of(target)

        response = client.get(
            f"/projects/{project['id']}/invitations/lookup",
            params={"email": "lookup-target-a@example.com"},
        )
        assert response.status_code == 200
        assert response.json()["user_id"] == str(target_id)

    def test_no_match_returns_404(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "b")

        response = client.get(
            f"/projects/{project['id']}/invitations/lookup",
            params={"email": "nobody-registered@example.com"},
        )
        assert response.status_code == 404

    def test_member_without_propose_capability_gets_403(self, client, sent_emails):
        """VIEWER has Project membership but lacks PROPOSE_INVITATION — same 403 the existing
        ID-based propose-invitation route already returns for this exact case."""
        _org, _ws, project = _setup_project(client, sent_emails, "c")
        new_client_for(client, sent_emails, "lookup-target-c@example.com")

        viewer = new_client_for(client, sent_emails, "lookup-viewer-c@example.com")
        viewer_id = user_id_of(viewer)
        seed_project_membership(viewer_id, project["id"], "VIEWER")

        response = viewer.get(
            f"/projects/{project['id']}/invitations/lookup",
            params={"email": "lookup-target-c@example.com"},
        )
        assert response.status_code == 403

    def test_non_member_gets_404(self, client, sent_emails):
        """A caller with no Project membership at all gets 404 (not 403) — the existing
        404-not-403 IDOR convention used everywhere else in this router."""
        _org, _ws, project = _setup_project(client, sent_emails, "d")
        new_client_for(client, sent_emails, "lookup-target-d@example.com")
        outsider = new_client_for(client, sent_emails, "lookup-outsider-d@example.com")

        response = outsider.get(
            f"/projects/{project['id']}/invitations/lookup",
            params={"email": "lookup-target-d@example.com"},
        )
        assert response.status_code == 404
