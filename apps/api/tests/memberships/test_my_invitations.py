"""Integration tests for "my invitations" discovery (feature 027)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    user_id_of,
)


def _setup_project(client, sent_emails, suffix: str):
    register_and_login(client, sent_emails, f"myinv-pm-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"MyInvCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": f"P-{suffix}", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


class TestMyInvitations:
    def test_approved_invitation_appears_and_is_acceptable(self, client, sent_emails):
        org, _ws, project = _setup_project(client, sent_emails, "a")
        invitee = new_client_for(client, sent_emails, "myinv-invitee-a@example.com")
        invitee_id = user_id_of(invitee)
        seed_organization_membership(invitee_id, org["id"], "MEMBER")

        invitation = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        ).json()
        client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")

        mine = invitee.get("/invitations/mine").json()["invitations"]
        assert len(mine) == 1
        assert mine[0]["project_id"] == project["id"]
        assert mine[0]["project_name"] == project["name"]

        accept = invitee.post(f"/invitations/{invitation['id']}/accept")
        assert accept.status_code == 200

    def test_pending_not_yet_approved_invitation_excluded(self, client, sent_emails):
        org, _ws, project = _setup_project(client, sent_emails, "b")
        invitee = new_client_for(client, sent_emails, "myinv-invitee-b@example.com")
        invitee_id = user_id_of(invitee)
        seed_organization_membership(invitee_id, org["id"], "MEMBER")

        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        )

        mine = invitee.get("/invitations/mine").json()["invitations"]
        assert mine == []

    def test_expired_invitation_excluded(self, client, sent_emails):
        import uuid
        from datetime import UTC, datetime, timedelta

        org, _ws, project = _setup_project(client, sent_emails, "c")
        invitee = new_client_for(client, sent_emails, "myinv-invitee-c@example.com")
        invitee_id = user_id_of(invitee)
        seed_organization_membership(invitee_id, org["id"], "MEMBER")

        invitation = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        ).json()
        client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")

        from agenith.identity.api import dependencies as deps_module
        from agenith.memberships.infrastructure.models import ProjectInvitationModel

        db = deps_module._session_factory()
        try:
            model = db.get(ProjectInvitationModel, uuid.UUID(invitation["id"]))
            model.expires_at = datetime.now(UTC) - timedelta(days=1)
            db.commit()
        finally:
            db.close()

        mine = invitee.get("/invitations/mine").json()["invitations"]
        assert mine == []

    def test_no_invitations_returns_empty_list(self, client, sent_emails):
        register_and_login(client, sent_emails, "myinv-lonely@example.com")
        assert client.get("/invitations/mine").json()["invitations"] == []
