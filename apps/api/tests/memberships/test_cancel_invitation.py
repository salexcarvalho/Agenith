"""Integration tests for canceling invitations (feature 004, US5: T050-T052)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_project_membership,
    user_id_of,
)


def _setup_pending_invitation(client, sent_emails, suffix: str):
    register_and_login(client, sent_emails, f"cxl-pm-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"CancelCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    invitee_client = new_client_for(client, sent_emails, f"cxl-invitee-{suffix}@example.com")
    invitee_id = user_id_of(invitee_client)
    invitation = client.post(
        f"/projects/{project['id']}/invitations",
        json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
    ).json()
    return org, ws, project, invitee_client, invitee_id, invitation


class TestCancelInvitation:
    def test_original_inviter_cancels_pending_invitation(self, client, sent_emails):
        _org, _ws, project, _invitee_client, _invitee_id, invitation = _setup_pending_invitation(
            client, sent_emails, "a"
        )

        resp = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/cancel")
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "canceled"

        later = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")
        assert later.status_code == 409

    def test_project_manager_not_original_inviter_cancels(self, client, sent_emails):
        _org, _ws, project, _invitee_client, _invitee_id, invitation = _setup_pending_invitation(
            client, sent_emails, "b"
        )

        other_pm_client = new_client_for(client, sent_emails, "other-pm-b@example.com")
        other_pm_id = user_id_of(other_pm_client)
        seed_project_membership(other_pm_id, project["id"], "PROJECT_MANAGER")

        resp = other_pm_client.post(
            f"/projects/{project['id']}/invitations/{invitation['id']}/cancel"
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "canceled"

    def test_non_inviter_non_pm_cannot_cancel(self, client, sent_emails):
        _org, _ws, project, _invitee_client, _invitee_id, invitation = _setup_pending_invitation(
            client, sent_emails, "c"
        )

        bystander_client = new_client_for(client, sent_emails, "bystander-c@example.com")
        bystander_id = user_id_of(bystander_client)
        seed_project_membership(bystander_id, project["id"], "MEMBER")

        resp = bystander_client.post(
            f"/projects/{project['id']}/invitations/{invitation['id']}/cancel"
        )
        assert resp.status_code == 403, resp.text
