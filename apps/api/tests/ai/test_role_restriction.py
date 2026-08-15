from tests.ai.conftest import VALID_KEYS, setup_org
from tests.tenancy_conftest_shared import new_client_for, seed_organization_membership, user_id_of


class TestRoleRestriction:
    def test_non_owner_member_denied_configure(self, client, sent_emails):
        org = setup_org(client, sent_emails, "role-restriction")
        member_client = new_client_for(client, sent_emails, "member-rr@example.com")
        member_id = user_id_of(member_client)
        seed_organization_membership(member_id, org["id"], "MEMBER")

        resp = member_client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        assert resp.status_code == 403
        assert resp.json()["detail"]["error"]["code"] == "ai_credential_manage_forbidden"

    def test_admin_also_denied_configure(self, client, sent_emails):
        org = setup_org(client, sent_emails, "role-restriction-admin")
        admin_client = new_client_for(client, sent_emails, "admin-rr@example.com")
        admin_id = user_id_of(admin_client)
        seed_organization_membership(admin_id, org["id"], "ADMIN")

        resp = admin_client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        assert resp.status_code == 403

    def test_non_owner_can_still_view_masked_providers(self, client, sent_emails):
        org = setup_org(client, sent_emails, "role-restriction-view")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        member_client = new_client_for(client, sent_emails, "member-rr-view@example.com")
        member_id = user_id_of(member_client)
        seed_organization_membership(member_id, org["id"], "MEMBER")

        resp = member_client.get(f"/organizations/{org['id']}/ai/providers")
        assert resp.status_code == 200
        assert len(resp.json()["providers"]) == 1

    def test_non_owner_denied_catalog_write(self, client, sent_emails):
        org = setup_org(client, sent_emails, "role-restriction-catalog")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        member_client = new_client_for(client, sent_emails, "member-rr-catalog@example.com")
        member_id = user_id_of(member_client)
        seed_organization_membership(member_id, org["id"], "MEMBER")

        resp = member_client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        )
        assert resp.status_code == 403
