"""Integration tests for invitation expiry (feature 004, US5: T049)."""
from tests.tenancy_conftest_shared import new_client_for, register_and_login, user_id_of


class TestInvitationExpiry:
    def test_expired_pending_invitation_rejected_on_approve(self, client, sent_emails):
        register_and_login(client, sent_emails, "exp-pm-a@example.com")
        org = client.post("/organizations", json={"name": "ExpiryCo-a"}).json()
        ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
        project = client.post(
            "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
        ).json()
        invitee_client = new_client_for(client, sent_emails, "exp-invitee-a@example.com")
        invitee_id = user_id_of(invitee_client)
        invitation = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        ).json()

        _force_expire_invitation(invitation["id"])

        resp = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "invitation_expired"

        resp2 = client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/reject")
        assert resp2.status_code == 409, resp2.text
        assert resp2.json()["detail"]["error"]["code"] == "invitation_expired"


def _force_expire_invitation(invitation_id: str) -> None:
    import uuid
    from datetime import UTC, datetime, timedelta

    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.infrastructure.models import ProjectInvitationModel

    db = deps_module._session_factory()
    try:
        model = db.query(ProjectInvitationModel).filter_by(id=uuid.UUID(invitation_id)).first()
        model.expires_at = datetime.now(UTC) - timedelta(days=1)
        db.commit()
    finally:
        db.close()
