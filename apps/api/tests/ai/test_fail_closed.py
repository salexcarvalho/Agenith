from tests.ai.conftest import VALID_KEYS, setup_org


class TestFailClosed:
    def test_register_against_provider_with_no_credential_rejected(self, client, sent_emails):
        org = setup_org(client, sent_emails, "fail-closed-register")

        resp = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "no_credential_for_provider"

    def test_removing_credential_cascades_disable_catalog_entries(self, client, sent_emails):
        org = setup_org(client, sent_emails, "fail-closed-cascade")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        entry = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        ).json()
        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})

        client.delete(f"/organizations/{org['id']}/ai/providers/openai/credential")

        catalog = client.get(f"/organizations/{org['id']}/ai/catalog").json()["entries"]
        assert catalog[0]["enabled"] is False

    def test_removed_credential_provider_no_longer_listed(self, client, sent_emails):
        org = setup_org(client, sent_emails, "fail-closed-listing")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        client.delete(f"/organizations/{org['id']}/ai/providers/openai/credential")

        listing = client.get(f"/organizations/{org['id']}/ai/providers").json()["providers"]
        assert listing == []

    def test_reconfigure_after_removal_keeps_dependent_catalog_entries_disabled(self, client, sent_emails):
        org = setup_org(client, sent_emails, "fail-closed-reconfigure")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        entry = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        ).json()
        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})

        client.delete(f"/organizations/{org['id']}/ai/providers/openai/credential")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )

        catalog = client.get(f"/organizations/{org['id']}/ai/catalog").json()["entries"]
        assert catalog[0]["enabled"] is False
