"""Feature 038 US2 — workspace model policy CRUD + validation (T009)."""
from tests.ai.conftest import setup_eligible_model


def _second_entry(client, org_id, provider="openai", model_id="gpt-4.1-mini", enabled=True):
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog",
        json={"provider": provider, "model_id": model_id, "capabilities": {}},
    ).json()
    if enabled:
        client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})
    return entry


def _catalog_entries(client, ws_id):
    return client.get(f"/workspaces/{ws_id}/ai/effective-catalog").json()["entries"]


class TestModelPolicy:
    def test_get_empty_policy(self, client, sent_emails):
        _org, ws, _ = setup_eligible_model(client, sent_emails, "pol-empty")
        resp = client.get(f"/workspaces/{ws['id']}/ai/model-policy")
        assert resp.status_code == 200, resp.text
        assert resp.json() == {"default_entry_id": None, "fallback_entry_id": None, "agent_overrides": {}}

    def test_put_and_get_roundtrip(self, client, sent_emails):
        org, ws, _ = setup_eligible_model(client, sent_emails, "pol-round")
        entries = _catalog_entries(client, ws["id"])
        default_id = entries[0]["id"]
        fallback = _second_entry(client, org["id"])
        put = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={
                "default_entry_id": default_id,
                "fallback_entry_id": fallback["id"],
                "agent_overrides": {"agenith-orchestrator": fallback["id"]},
            },
        )
        assert put.status_code == 200, put.text
        got = client.get(f"/workspaces/{ws['id']}/ai/model-policy").json()
        assert got["default_entry_id"] == default_id
        assert got["fallback_entry_id"] == fallback["id"]
        assert got["agent_overrides"] == {"agenith-orchestrator": fallback["id"]}

    def test_disabled_entry_rejected(self, client, sent_emails):
        org, ws, _ = setup_eligible_model(client, sent_emails, "pol-disabled")
        disabled = _second_entry(client, org["id"], model_id="gpt-x", enabled=False)
        resp = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={"default_entry_id": disabled["id"], "agent_overrides": {}},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "entry_not_eligible"

    def test_unknown_agent_rejected(self, client, sent_emails):
        _org, ws, _ = setup_eligible_model(client, sent_emails, "pol-agent")
        entries = _catalog_entries(client, ws["id"])
        resp = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={
                "default_entry_id": entries[0]["id"],
                "agent_overrides": {"agent-that-does-not-exist": entries[0]["id"]},
            },
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "unknown_agent"
