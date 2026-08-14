"""Integration tests for proposing project invitations (feature 004, US2: T028-T031)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_project_membership,
    user_id_of,
)


def _setup_project(client, sent_emails, suffix: str):
    register_and_login(client, sent_emails, f"pi-pm-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"InviteCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


class TestProposeInvitation:
    def test_member_with_invite_capability_proposes_invitation(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "a")

        editor_client = new_client_for(client, sent_emails, "editor-a@example.com")
        editor_id = user_id_of(editor_client)
        seed_project_membership(editor_id, project["id"], "EDITOR")

        invitee_client = new_client_for(client, sent_emails, "invitee-a@example.com")
        invitee_id = user_id_of(invitee_client)

        resp = editor_client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["state"] == "pending"

        # Invitee has no access as a result of this action alone.
        access_check = invitee_client.patch(
            f"/projects/{project['id']}/members/{invitee_id}", json={"role": "MEMBER"}
        )
        assert access_check.status_code == 404

    def test_viewer_without_invite_capability_denied(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "b")

        viewer_client = new_client_for(client, sent_emails, "viewer-b@example.com")
        viewer_id = user_id_of(viewer_client)
        seed_project_membership(viewer_id, project["id"], "VIEWER")

        invitee_client = new_client_for(client, sent_emails, "invitee-b@example.com")
        invitee_id = user_id_of(invitee_client)

        resp = viewer_client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        )
        assert resp.status_code == 403, resp.text

    def test_invitee_already_member_conflict(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "c")

        already_member_client = new_client_for(client, sent_emails, "already-c@example.com")
        already_member_id = user_id_of(already_member_client)
        seed_project_membership(already_member_id, project["id"], "MEMBER")

        resp = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(already_member_id), "suggested_role": "EDITOR"},
        )
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "already_member"

    def test_duplicate_pending_invitation_conflict(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "d")

        invitee_client = new_client_for(client, sent_emails, "invitee-d@example.com")
        invitee_id = user_id_of(invitee_client)

        first = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        )
        assert first.status_code == 201

        second = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "EDITOR"},
        )
        assert second.status_code == 409, second.text
        assert second.json()["detail"]["error"]["code"] == "invitation_already_pending"
