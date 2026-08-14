"""Integration tests for revoking project membership (feature 004, US5: T053)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_project_membership,
    user_id_of,
)


class TestRevokeMembership:
    def test_project_manager_revokes_membership_effective_next_request(self, client, sent_emails):
        register_and_login(client, sent_emails, "rev-pm-a@example.com")
        org = client.post("/organizations", json={"name": "RevokeCo-a"}).json()
        ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
        project = client.post(
            "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
        ).json()

        member_client = new_client_for(client, sent_emails, "rev-member-a@example.com")
        member_id = user_id_of(member_client)
        seed_project_membership(member_id, project["id"], "MEMBER")

        # Confirm access exists before revoke.
        before = member_client.post(f"/projects/{project['id']}/invitations")
        assert before.status_code in (403, 422)  # member has no invite capability but IS a member

        resp = client.post(f"/projects/{project['id']}/members/{member_id}/revoke")
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "revoked"

        # Subsequent request by the affected user → 404, consistent with 003's guarantee.
        after = member_client.patch(
            f"/projects/{project['id']}/members/{member_id}", json={"role": "EDITOR"}
        )
        assert after.status_code == 404, after.text
