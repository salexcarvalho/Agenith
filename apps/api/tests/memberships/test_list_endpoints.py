"""Integration tests for invitation and audit-event list endpoints (feature 004, US5: T057)."""
from tests.tenancy_conftest_shared import new_client_for, register_and_login, user_id_of


class TestListInvitations:
    def test_list_invitations_requires_project_membership(self, client, sent_emails):
        register_and_login(client, sent_emails, "list-pm-a@example.com")
        org = client.post("/organizations", json={"name": "ListCo-a"}).json()
        ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
        project = client.post(
            "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
        ).json()
        invitee_client = new_client_for(client, sent_emails, "list-invitee-a@example.com")
        invitee_id = user_id_of(invitee_client)
        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(invitee_id), "suggested_role": "MEMBER"},
        )

        resp = client.get(f"/projects/{project['id']}/invitations")
        assert resp.status_code == 200, resp.text
        assert len(resp.json()["invitations"]) == 1

        outsider_client = new_client_for(client, sent_emails, "list-outsider-a@example.com")
        denied = outsider_client.get(f"/projects/{project['id']}/invitations")
        assert denied.status_code == 404


class TestListAuthorizationAuditEvents:
    def test_list_audit_events_scoped_to_caller_organization(self, client, sent_emails):
        register_and_login(client, sent_emails, "audit-owner-a@example.com")
        org = client.post("/organizations", json={"name": "AuditCo-a"}).json()
        owner_id = user_id_of(client)

        # OWNER role reassignment to itself generates a role_assigned audit event.
        client.patch(f"/organizations/{org['id']}/members/{owner_id}", json={"role": "OWNER"})

        resp = client.get(f"/authorization-audit-events?organization_id={org['id']}")
        assert resp.status_code == 200, resp.text
        assert len(resp.json()["events"]) >= 1

        outsider_client = new_client_for(client, sent_emails, "audit-outsider-a@example.com")
        denied = outsider_client.get(f"/authorization-audit-events?organization_id={org['id']}")
        assert denied.status_code == 404
