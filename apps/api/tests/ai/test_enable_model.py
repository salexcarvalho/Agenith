from tests.ai.conftest import VALID_KEYS, setup_org_and_workspace


class TestEnableModel:
    def test_enable_model_appears_in_effective_catalog(self, client, sent_emails):
        org, ws = setup_org_and_workspace(client, sent_emails, "enable")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        entry = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        ).json()

        before = client.get(f"/workspaces/{ws['id']}/ai/effective-catalog").json()["entries"]
        assert before == []

        resp = client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})
        assert resp.status_code == 200
        assert resp.json()["enabled"] is True

        after = client.get(f"/workspaces/{ws['id']}/ai/effective-catalog").json()["entries"]
        assert len(after) == 1
        assert after[0]["id"] == entry["id"]

    def test_disable_removes_from_effective_catalog(self, client, sent_emails):
        org, ws = setup_org_and_workspace(client, sent_emails, "disable")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        entry = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        ).json()
        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})

        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": False})

        after = client.get(f"/workspaces/{ws['id']}/ai/effective-catalog").json()["entries"]
        assert after == []
