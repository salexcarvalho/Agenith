"""Integration tests for accepting invitations (feature 004, US4: T041-T046)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    seed_workspace_membership,
    user_id_of,
)


def _setup_approved_invitation(client, sent_emails, suffix: str):
    register_and_login(client, sent_emails, f"acc-pm-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"AcceptCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()

    invitee_client = new_client_for(client, sent_emails, f"acc-invitee-{suffix}@example.com")
    invitee_id = user_id_of(invitee_client)
    # FR-013 re-verifies Organization membership at acceptance time — the invitee
    # must already belong to the Project's parent Organization for accept to succeed.
    seed_organization_membership(invitee_id, org["id"], "MEMBER")

    invitation = client.post(
        f"/projects/{project['id']}/invitations",
        json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
    ).json()

    client.post(f"/projects/{project['id']}/invitations/{invitation['id']}/approve")

    return org, ws, project, invitee_client, invitee_id, invitation


class TestAcceptInvitation:
    def test_invitee_with_no_workspace_association_accepts(self, client, sent_emails):
        _org, _ws, project, invitee_client, invitee_id, invitation = _setup_approved_invitation(
            client, sent_emails, "a"
        )

        resp = invitee_client.post(f"/invitations/{invitation['id']}/accept")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["project_id"] == project["id"]
        assert body["role"] == "MEMBER"
        assert body["workspace_membership_created"] is True

        # Invitee can now access the Project (has a ProjectMembership row; lacks
        # PROJECT_MANAGER capability to self-assign approver, so 403 not 404).
        access = invitee_client.patch(
            f"/projects/{project['id']}/members/{invitee_id}", json={"approver": True}
        )
        assert access.status_code == 403, access.text

    def test_invitee_with_existing_workspace_membership_not_duplicated(self, client, sent_emails):
        _org, ws, _project, invitee_client, invitee_id, invitation = _setup_approved_invitation(
            client, sent_emails, "b"
        )
        seed_workspace_membership(invitee_id, ws["id"], "VIEWER")

        resp = invitee_client.post(f"/invitations/{invitation['id']}/accept")
        assert resp.status_code == 200, resp.text
        assert resp.json()["workspace_membership_created"] is False

    def test_accept_still_pending_invitation_fails(self, client, sent_emails):
        register_and_login(client, sent_emails, "acc-pm-c@example.com")
        org = client.post("/organizations", json={"name": "AcceptCo-c"}).json()
        ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
        project = client.post(
            "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
        ).json()
        invitee_client = new_client_for(client, sent_emails, "acc-invitee-c@example.com")
        invitee_id = user_id_of(invitee_client)
        invitation = client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        ).json()
        # not approved yet

        resp = invitee_client.post(f"/invitations/{invitation['id']}/accept")
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "invitation_not_approved"

    def test_expired_approved_invitation_rejected_on_accept(self, client, sent_emails):
        _org, _ws, _project, invitee_client, _invitee_id, invitation = _setup_approved_invitation(
            client, sent_emails, "d"
        )

        _force_expire_invitation(invitation["id"])

        resp = invitee_client.post(f"/invitations/{invitation['id']}/accept")
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "invitation_expired"

    def test_revoked_organization_membership_blocks_acceptance(self, client, sent_emails):
        org, _ws, _project, invitee_client, invitee_id, invitation = _setup_approved_invitation(
            client, sent_emails, "e"
        )

        _revoke_organization_membership(invitee_id, org["id"])

        resp = invitee_client.post(f"/invitations/{invitation['id']}/accept")
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "membership_path_invalid"

    def test_non_invitee_cannot_accept(self, client, sent_emails):
        _org, _ws, _project, _invitee_client, _invitee_id, invitation = _setup_approved_invitation(
            client, sent_emails, "f"
        )

        stranger_client = new_client_for(client, sent_emails, "stranger-f@example.com")

        resp = stranger_client.post(f"/invitations/{invitation['id']}/accept")
        assert resp.status_code == 403, resp.text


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


def _revoke_organization_membership(user_id, organization_id) -> None:
    import uuid

    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.infrastructure.models import OrganizationMembershipModel

    db = deps_module._session_factory()
    try:
        db.query(OrganizationMembershipModel).filter_by(
            user_id=uuid.UUID(str(user_id)), organization_id=uuid.UUID(str(organization_id))
        ).delete()
        db.commit()
    finally:
        db.close()
