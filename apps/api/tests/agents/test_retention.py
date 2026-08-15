import sqlalchemy as sa

from tests.agents.conftest import enable, setup_project, user_id_of
from tests.tenancy_conftest_shared import seed_workspace_membership


def _second_project_same_org(client, sent_emails, org, suffix: str):
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": f"WS-{suffix}"}).json()
    seed_workspace_membership(user_id_of(client), ws["id"], "OWNER")
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": f"P-{suffix}", "visibility": "WORKSPACE"}
    ).json()
    return ws, project


class TestRetention:
    def test_retention_window_excludes_expired_record_from_same_project_read(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "retention-same")
        enable(client, project["id"])
        client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        assert len(client.get(f"/projects/{project['id']}/memory").json()) >= 1

        resp = client.put(f"/projects/{project['id']}/memory/retention-policy", json={"window_days": 0})
        assert resp.status_code == 200

        assert client.get(f"/projects/{project['id']}/memory").json() == []

    def test_retention_window_also_excludes_from_cross_project_read(self, client, sent_emails):
        org, _ws_a, project_a = setup_project(client, sent_emails, "retention-cross-a")
        enable(client, project_a["id"])
        client.post(
            f"/projects/{project_a['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        _ws_b, project_b = _second_project_same_org(client, sent_emails, org, "retention-cross-b")
        client.post(
            "/memory/grants",
            json={"source_project_id": project_a["id"], "target_project_id": project_b["id"], "reason": "collab"},
        )
        assert client.get(f"/projects/{project_b['id']}/memory/from/{project_a['id']}").json() != []

        client.put(f"/projects/{project_a['id']}/memory/retention-policy", json={"window_days": 0})

        assert client.get(f"/projects/{project_b['id']}/memory/from/{project_a['id']}").json() == []

    def test_explicit_deletion_removes_record_everywhere_and_is_audited(self, client, sent_emails, db_engine):
        org, _ws_a, project_a = setup_project(client, sent_emails, "retention-delete-a")
        enable(client, project_a["id"])
        client.post(
            f"/projects/{project_a['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        _ws_b, project_b = _second_project_same_org(client, sent_emails, org, "retention-delete-b")
        client.post(
            "/memory/grants",
            json={"source_project_id": project_a["id"], "target_project_id": project_b["id"], "reason": "collab"},
        )
        record = client.get(f"/projects/{project_a['id']}/memory").json()[0]

        resp = client.delete(f"/projects/{project_a['id']}/memory/{record['id']}")
        assert resp.status_code == 204

        assert client.get(f"/projects/{project_a['id']}/memory").json() == []
        assert client.get(f"/projects/{project_b['id']}/memory/from/{project_a['id']}").json() == []

        with db_engine.begin() as conn:
            rows = conn.execute(
                sa.text("SELECT event_type FROM authorization_audit_events WHERE event_type = :t"),
                {"t": "memory_record_deleted"},
            ).fetchall()
        assert len(rows) == 1
