from tests.ai.conftest import VALID_KEYS, setup_org, setup_org_and_workspace
from tests.tenancy_conftest_shared import seed_workspace_membership, user_id_of


def _setup_enabled_model(client, org):
    client.post(
        f"/organizations/{org['id']}/ai/providers/openai/credential", json={"api_key": VALID_KEYS["openai"]}
    )
    entry = client.post(
        f"/organizations/{org['id']}/ai/catalog",
        json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
    ).json()
    client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})
    return entry


class TestWorkspaceOverride:
    def test_override_without_permission_rejected(self, client, sent_emails):
        org, ws = setup_org_and_workspace(client, sent_emails, "override-denied")
        entry = _setup_enabled_model(client, org)

        resp = client.put(f"/workspaces/{ws['id']}/ai/overrides/{entry['id']}")
        assert resp.status_code == 403
        assert resp.json()["detail"]["error"]["code"] == "override_not_permitted"

    def test_grant_then_override_narrows_effective_catalog(self, client, sent_emails):
        org, ws = setup_org_and_workspace(client, sent_emails, "override-granted")
        entry = _setup_enabled_model(client, org)

        grant = client.patch(f"/workspaces/{ws['id']}/ai/override-permission", json={"permitted": True})
        assert grant.status_code == 200
        assert grant.json()["override_permitted"] is True

        override = client.put(f"/workspaces/{ws['id']}/ai/overrides/{entry['id']}")
        assert override.status_code == 201

        effective = client.get(f"/workspaces/{ws['id']}/ai/effective-catalog").json()["entries"]
        assert effective == []

    def test_override_in_one_workspace_does_not_affect_another(self, client, sent_emails):
        org = setup_org(client, sent_emails, "override-isolation")
        user_id = user_id_of(client)
        ws_a = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS-A"}).json()
        ws_b = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS-B"}).json()
        seed_workspace_membership(user_id, ws_a["id"], "OWNER")
        seed_workspace_membership(user_id, ws_b["id"], "OWNER")
        entry = _setup_enabled_model(client, org)

        client.patch(f"/workspaces/{ws_a['id']}/ai/override-permission", json={"permitted": True})
        client.put(f"/workspaces/{ws_a['id']}/ai/overrides/{entry['id']}")

        a_effective = client.get(f"/workspaces/{ws_a['id']}/ai/effective-catalog").json()["entries"]
        b_effective = client.get(f"/workspaces/{ws_b['id']}/ai/effective-catalog").json()["entries"]
        assert a_effective == []
        assert len(b_effective) == 1

    def test_removing_override_restores_workspace_effective_catalog(self, client, sent_emails):
        org, ws = setup_org_and_workspace(client, sent_emails, "override-remove")
        entry = _setup_enabled_model(client, org)

        client.patch(f"/workspaces/{ws['id']}/ai/override-permission", json={"permitted": True})
        client.put(f"/workspaces/{ws['id']}/ai/overrides/{entry['id']}")
        assert client.get(f"/workspaces/{ws['id']}/ai/effective-catalog").json()["entries"] == []

        remove = client.delete(f"/workspaces/{ws['id']}/ai/overrides/{entry['id']}")
        assert remove.status_code == 204

        restored = client.get(f"/workspaces/{ws['id']}/ai/effective-catalog").json()["entries"]
        assert len(restored) == 1
        assert restored[0]["id"] == entry["id"]

    def test_org_level_disable_always_wins_over_workspace_state(self, client, sent_emails):
        """No override can ever re-enable a model the Organization has disabled (FR-012 never-widen)."""
        org, ws = setup_org_and_workspace(client, sent_emails, "override-org-wins")
        entry = _setup_enabled_model(client, org)

        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": False})

        effective = client.get(f"/workspaces/{ws['id']}/ai/effective-catalog").json()["entries"]
        assert effective == []
