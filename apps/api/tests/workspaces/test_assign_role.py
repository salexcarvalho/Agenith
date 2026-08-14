"""Integration tests for workspace role assignment (feature 004, US1: T021)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    user_id_of,
)


class TestWorkspaceRoleAssignment:
    def test_org_owner_assigns_workspace_role_scoped_to_one_workspace(self, client, sent_emails):
        register_and_login(client, sent_emails, "wsowner@example.com")
        org = client.post("/organizations", json={"name": "WsCo"}).json()

        ws_a = client.post(
            "/workspaces", json={"organization_id": org["id"], "name": "WS A"}
        ).json()
        ws_b = client.post(
            "/workspaces", json={"organization_id": org["id"], "name": "WS B"}
        ).json()

        member_client = new_client_for(client, sent_emails, "wsmember@example.com")
        member_id = user_id_of(member_client)
        seed_organization_membership(member_id, org["id"], "MEMBER")

        resp = client.patch(
            f"/workspaces/{ws_a['id']}/members/{member_id}", json={"role": "ADMIN"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["role"] == "ADMIN"

        # Scoped to WS A only — member still has no role-assignment reflected in WS B,
        # so assigning them there is a fresh grant, not an update of the WS A row.
        resp_b = client.patch(
            f"/workspaces/{ws_b['id']}/members/{member_id}", json={"role": "VIEWER"}
        )
        assert resp_b.status_code == 200, resp_b.text
        assert resp_b.json()["role"] == "VIEWER"
