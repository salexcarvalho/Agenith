import sqlalchemy as sa

from tests.agents.conftest import enable, new_client_for, setup_project, user_id_of
from tests.tenancy_conftest_shared import seed_workspace_membership


def _second_project_same_org(client, sent_emails, org, suffix: str):
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": f"WS-{suffix}"}).json()
    seed_workspace_membership(user_id_of(client), ws["id"], "OWNER")
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": f"P-{suffix}", "visibility": "WORKSPACE"}
    ).json()
    return ws, project


class TestGrants:
    def test_grant_enables_cross_project_read_and_logs_access(self, client, sent_emails, db_engine):
        org, _ws_a, project_a = setup_project(client, sent_emails, "grant-a")
        enable(client, project_a["id"])
        client.post(
            f"/projects/{project_a['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        _ws_b, project_b = _second_project_same_org(client, sent_emails, org, "grant-b")

        grant = client.post(
            "/memory/grants",
            json={"source_project_id": project_a["id"], "target_project_id": project_b["id"], "reason": "collab"},
        )
        assert grant.status_code == 201

        resp = client.get(f"/projects/{project_b['id']}/memory/from/{project_a['id']}")
        assert resp.status_code == 200
        assert len(resp.json()) >= 1

        with db_engine.begin() as conn:
            rows = conn.execute(sa.text("SELECT id FROM memory_access_logs")).fetchall()
        assert len(rows) >= 1

    def test_revoked_grant_denies_immediately(self, client, sent_emails):
        org, _ws_a, project_a = setup_project(client, sent_emails, "grant-revoke-a")
        enable(client, project_a["id"])
        client.post(
            f"/projects/{project_a['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        _ws_b, project_b = _second_project_same_org(client, sent_emails, org, "grant-revoke-b")

        grant = client.post(
            "/memory/grants",
            json={"source_project_id": project_a["id"], "target_project_id": project_b["id"], "reason": "collab"},
        ).json()
        assert client.get(f"/projects/{project_b['id']}/memory/from/{project_a['id']}").json() != []

        revoke_resp = client.delete(f"/memory/grants/{grant['id']}")
        assert revoke_resp.status_code == 204

        resp = client.get(f"/projects/{project_b['id']}/memory/from/{project_a['id']}")
        assert resp.json() == []

    def test_grant_without_dual_scope_authority_denied(self, client, sent_emails):
        org, ws_a, project_a = setup_project(client, sent_emails, "grant-noauth-a")
        _ws_b, project_b = _second_project_same_org(client, sent_emails, org, "grant-noauth-b")

        # Workspace ADMIN of project_a's Workspace only — not OWNER of a Workspace/Organization
        # spanning both Projects, so authority over the pair is not established.
        admin = new_client_for(client, sent_emails, "grant-admin-only@example.com")
        seed_workspace_membership(user_id_of(admin), ws_a["id"], "ADMIN")

        resp = admin.post(
            "/memory/grants",
            json={"source_project_id": project_a["id"], "target_project_id": project_b["id"], "reason": "collab"},
        )
        assert resp.status_code == 403

    def test_grant_by_plain_project_member_denied(self, client, sent_emails):
        org, _ws_a, project_a = setup_project(client, sent_emails, "grant-member-a")
        _ws_b, project_b = _second_project_same_org(client, sent_emails, org, "grant-member-b")

        from tests.tenancy_conftest_shared import seed_project_membership

        member = new_client_for(client, sent_emails, "grant-plain-member@example.com")
        seed_project_membership(user_id_of(member), project_a["id"], role="MEMBER")

        resp = member.post(
            "/memory/grants",
            json={"source_project_id": project_a["id"], "target_project_id": project_b["id"], "reason": "collab"},
        )
        assert resp.status_code == 403
