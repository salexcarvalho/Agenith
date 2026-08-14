"""Integration tests for direct project role assignment (feature 004, US1: T024a, T024b)."""
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_project_membership,
    user_id_of,
)


def _setup_project(client, sent_emails, suffix: str):
    register_and_login(client, sent_emails, f"pm-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"ProjCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


class TestProjectRoleAssignment:
    def test_project_manager_promotes_existing_member(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "a")

        member_client = new_client_for(client, sent_emails, "member-a@example.com")
        member_id = user_id_of(member_client)
        seed_project_membership(member_id, project["id"], "MEMBER")

        resp = client.patch(
            f"/projects/{project['id']}/members/{member_id}",
            json={"role": "PROJECT_MANAGER"},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["role"] == "PROJECT_MANAGER"

    def test_direct_assignment_cannot_grant_brand_new_access(self, client, sent_emails):
        _org, _ws, project = _setup_project(client, sent_emails, "b")

        stranger_client = new_client_for(client, sent_emails, "stranger-b@example.com")
        stranger_id = user_id_of(stranger_client)
        # stranger_id has NO existing ProjectMembership row.

        resp = client.patch(
            f"/projects/{project['id']}/members/{stranger_id}",
            json={"role": "EDITOR"},
        )
        assert resp.status_code == 404, resp.text
