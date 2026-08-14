"""Integration tests for the last-owner guard (feature 004, US1: T023, T024, FR-003)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    user_id_of,
)


class TestLastOwnerGuard:
    def test_demoting_the_sole_owner_is_rejected(self, client, sent_emails):
        register_and_login(client, sent_emails, "sole-owner@example.com")
        org = client.post("/organizations", json={"name": "SoleCo"}).json()
        owner_id = user_id_of(client)

        resp = client.patch(
            f"/organizations/{org['id']}/members/{owner_id}", json={"role": "MEMBER"}
        )
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "last_owner_required"

        resp2 = client.patch(f"/organizations/{org['id']}/members/{owner_id}", json={"role": "OWNER"})
        assert resp2.status_code == 200

    def test_demoting_one_of_two_owners_is_allowed(self, client, sent_emails):
        register_and_login(client, sent_emails, "owner-a@example.com")
        org = client.post("/organizations", json={"name": "TwoOwnerCo"}).json()
        owner_a_id = user_id_of(client)

        owner_b_client = new_client_for(client, sent_emails, "owner-b@example.com")
        owner_b_id = user_id_of(owner_b_client)
        seed_organization_membership(owner_b_id, org["id"], "OWNER")

        resp = client.patch(
            f"/organizations/{org['id']}/members/{owner_a_id}", json={"role": "ADMIN"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["role"] == "ADMIN"
