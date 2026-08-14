"""Integration tests for approving/rejecting invitations (feature 004, US3: T034-T037)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_project_membership,
    user_id_of,
)


def _setup_project_with_invitation(client, sent_emails, suffix: str, invitee_email: str | None = None):
    register_and_login(client, sent_emails, f"ar-pm-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"ApproveCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()

    invitee_client = new_client_for(
        client, sent_emails, invitee_email or f"ar-invitee-{suffix}@example.com"
    )
    invitee_id = user_id_of(invitee_client)

    invitation = client.post(
        f"/projects/{project['id']}/invitations",
        json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
    ).json()

    return org, ws, project, invitee_client, invitation


class TestApproveRejectInvitation:
    def test_project_manager_approves_pending_invitation(self, client, sent_emails):
        _org, _ws, project, _invitee_client, invitation = _setup_project_with_invitation(
            client, sent_emails, "a"
        )

        resp = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["state"] == "approved"
        assert body["decided_at"] is not None

    def test_project_manager_rejects_then_approve_fails(self, client, sent_emails):
        _org, _ws, project, _invitee_client, invitation = _setup_project_with_invitation(
            client, sent_emails, "b"
        )

        resp = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/reject")
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "rejected"

        second = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")
        assert second.status_code == 409, second.text
        assert second.json()["detail"]["error"]["code"] == "invitation_not_pending"

    def test_non_project_manager_including_approver_flag_denied(self, client, sent_emails):
        _org, _ws, project, _invitee_client, invitation = _setup_project_with_invitation(
            client, sent_emails, "c"
        )

        # A Project member with the `approver` flag set but role != PROJECT_MANAGER —
        # per data-model.md's FR-008 scope note, approval authority is role-gated only.
        approver_flagged_client = new_client_for(client, sent_emails, "approver-flag-c@example.com")
        approver_flagged_id = user_id_of(approver_flagged_client)
        seed_project_membership(approver_flagged_id, project["id"], "MEMBER", approver=True)

        resp = approver_flagged_client.post(
            f"/projects/{project['id']}/invitations/{invitation['id']}/approve"
        )
        assert resp.status_code == 403, resp.text

    def test_either_of_two_project_managers_decision_is_final(self, client, sent_emails):
        _org, _ws, project, _invitee_client, invitation = _setup_project_with_invitation(
            client, sent_emails, "d"
        )

        second_pm_client = new_client_for(client, sent_emails, "second-pm-d@example.com")
        second_pm_id = user_id_of(second_pm_client)
        seed_project_membership(second_pm_id, project["id"], "PROJECT_MANAGER")

        resp = second_pm_client.post(
            f"/projects/{project['id']}/invitations/{invitation['id']}/approve"
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "approved"

        # Original PM's later attempt sees it's already decided.
        again = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/reject")
        assert again.status_code == 409
