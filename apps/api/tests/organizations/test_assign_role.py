"""Integration tests for organization role assignment (feature 004, US1: T020, T022)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    user_id_of,
)


class TestOrganizationRoleAssignment:
    def test_assign_role_organization_owner_to_member(self, client, sent_emails):
        register_and_login(client, sent_emails, "owner@example.com")
        org = client.post("/organizations", json={"name": "Acme"}).json()

        member_client = new_client_for(client, sent_emails, "member@example.com")
        member_id = user_id_of(member_client)
        seed_organization_membership(member_id, org["id"], "MEMBER")

        resp = client.patch(
            f"/organizations/{org['id']}/members/{member_id}", json={"role": "ADMIN"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["role"] == "ADMIN"

    def test_assign_role_non_owner_member_denied(self, client, sent_emails):
        register_and_login(client, sent_emails, "owner2@example.com")
        org = client.post("/organizations", json={"name": "Acme2"}).json()

        member_client = new_client_for(client, sent_emails, "member2@example.com")
        member_id = user_id_of(member_client)
        seed_organization_membership(member_id, org["id"], "MEMBER")

        third_client = new_client_for(client, sent_emails, "third2@example.com")
        third_id = user_id_of(third_client)
        seed_organization_membership(third_id, org["id"], "MEMBER")

        # member (plain MEMBER, no ASSIGN_ORG_ROLE capability) attempts to promote third_id
        resp = member_client.patch(
            f"/organizations/{org['id']}/members/{third_id}", json={"role": "ADMIN"}
        )
        assert resp.status_code == 403, resp.text
