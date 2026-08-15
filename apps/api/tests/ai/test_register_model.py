from tests.ai.conftest import VALID_KEYS, setup_org


class TestRegisterModel:
    def test_register_model_defaults_disabled(self, client, sent_emails):
        org = setup_org(client, sent_emails, "register")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )

        resp = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {"context_window": 128000}},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["enabled"] is False
        assert body["model_id"] == "gpt-4.1"
        assert body["capabilities"]["context_window"] == 128000

    def test_registered_model_appears_in_admin_catalog_listing(self, client, sent_emails):
        org = setup_org(client, sent_emails, "register-list")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        )

        listing = client.get(f"/organizations/{org['id']}/ai/catalog").json()["entries"]
        assert len(listing) == 1
        assert listing[0]["enabled"] is False
