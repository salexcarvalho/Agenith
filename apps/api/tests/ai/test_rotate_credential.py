from tests.ai.conftest import VALID_KEYS, setup_org


class TestRotateCredential:
    def test_rotate_replaces_old_key_and_returns_new_mask(self, client, sent_emails):
        org = setup_org(client, sent_emails, "rotate")
        old_key = VALID_KEYS["openai"]
        new_key = "sk-" + "z" * 30

        first_resp = client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential", json={"api_key": old_key}
        )
        assert first_resp.status_code == 201
        first = first_resp.json()
        assert first["masked_display"].endswith(old_key[-4:])

        second_resp = client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential", json={"api_key": new_key}
        )
        assert second_resp.status_code == 200
        second = second_resp.json()
        assert second["masked_display"].endswith(new_key[-4:])
        assert second["masked_display"] != first["masked_display"]

        listing = client.get(f"/organizations/{org['id']}/ai/providers").json()
        assert len(listing["providers"]) == 1

    def test_rotation_does_not_cascade_disable_catalog_entries(self, client, sent_emails):
        org = setup_org(client, sent_emails, "rotate-no-cascade")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        entry = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        ).json()
        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})

        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": "sk-" + "y" * 30},
        )

        catalog = client.get(f"/organizations/{org['id']}/ai/catalog").json()["entries"]
        assert catalog[0]["enabled"] is True
