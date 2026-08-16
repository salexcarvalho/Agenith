"""Integration tests for invitation and audit-event list endpoints (feature 004, US5: T057)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    user_id_of,
)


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


class TestListMembers:
    def test_admin_lists_organization_users_and_can_change_role(self, client, sent_emails):
        register_and_login(client, sent_emails, "org-list-owner@example.com")
        org = client.post("/organizations", json={"name": "Org roster"}).json()
        admin = new_client_for(client, sent_emails, "org-list-admin@example.com")
        admin_id = user_id_of(admin)
        member = new_client_for(client, sent_emails, "org-list-member@example.com")
        member_id = user_id_of(member)
        seed_organization_membership(admin_id, org["id"], "ADMIN")
        seed_organization_membership(member_id, org["id"], "MEMBER")

        listed = admin.get(f"/organizations/{org['id']}/members")
        assert listed.status_code == 200, listed.text
        assert {row["email"] for row in listed.json()["members"]} == {
            "org-list-owner@example.com", "org-list-admin@example.com", "org-list-member@example.com",
        }
        changed = admin.patch(
            f"/organizations/{org['id']}/members/{member_id}", json={"role": "ADMIN"}
        )
        assert changed.status_code == 200, changed.text

    def test_plain_member_cannot_list_organization_admin_roster(self, client, sent_emails):
        register_and_login(client, sent_emails, "org-deny-owner@example.com")
        org = client.post("/organizations", json={"name": "Org deny"}).json()
        member = new_client_for(client, sent_emails, "org-deny-member@example.com")
        seed_organization_membership(user_id_of(member), org["id"], "MEMBER")
        assert member.get(f"/organizations/{org['id']}/members").status_code == 403

    def test_list_members_requires_project_membership(self, client, sent_emails):
        register_and_login(client, sent_emails, "list-mem-a@example.com")
        owner_id = user_id_of(client)
        org = client.post("/organizations", json={"name": "MemberCo-a"}).json()
        ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
        project = client.post(
            "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
        ).json()

        resp = client.get(f"/projects/{project['id']}/members")
        assert resp.status_code == 200, resp.text
        members = resp.json()["members"]
        assert len(members) == 1
        assert members[0]["user_id"] == str(owner_id)
        assert members[0]["email"] == "list-mem-a@example.com"
        assert members[0]["role"] == "PROJECT_MANAGER"

        outsider_client = new_client_for(client, sent_emails, "list-mem-outsider-a@example.com")
        denied = outsider_client.get(f"/projects/{project['id']}/members")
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
