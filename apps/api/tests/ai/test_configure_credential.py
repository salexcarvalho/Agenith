from tests.ai.conftest import VALID_KEYS, setup_org


class TestConfigureCredential:
    def test_configure_credential_masked_response_only(self, client, sent_emails):
        org = setup_org(client, sent_emails, "configure")

        resp = client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["provider"] == "openai"
        assert VALID_KEYS["openai"] not in str(body)
        assert body["masked_display"].endswith(VALID_KEYS["openai"][-4:])
        assert "api_key" not in body
        assert "encrypted_value" not in body

    def test_malformed_key_format_rejected(self, client, sent_emails):
        org = setup_org(client, sent_emails, "malformed")

        resp = client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": "not-a-valid-key"},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "invalid_key_format"

        listing = client.get(f"/organizations/{org['id']}/ai/providers").json()
        assert listing["providers"] == []

    def test_configured_provider_appears_in_listing(self, client, sent_emails):
        org = setup_org(client, sent_emails, "listing")
        client.post(
            f"/organizations/{org['id']}/ai/providers/anthropic/credential",
            json={"api_key": VALID_KEYS["anthropic"]},
        )

        listing = client.get(f"/organizations/{org['id']}/ai/providers").json()
        assert len(listing["providers"]) == 1
        assert listing["providers"][0]["provider"] == "anthropic"
        assert listing["providers"][0]["model_count"] == 0

    def test_reconfigure_after_removal_is_201_not_500(self, client, sent_emails):
        """Removing then re-configuring must revive the row, not violate the unique constraint."""
        org = setup_org(client, sent_emails, "reconfigure")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        client.delete(f"/organizations/{org['id']}/ai/providers/openai/credential")

        resp = client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        assert resp.status_code == 201
        listing = client.get(f"/organizations/{org['id']}/ai/providers").json()["providers"]
        assert len(listing) == 1
