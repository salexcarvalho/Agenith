import sqlalchemy as sa

from tests.agents.conftest import enable, setup_project


def _audit_rows(db_engine, event_type: str) -> list:
    with db_engine.begin() as conn:
        return conn.execute(
            sa.text("SELECT event_type, event_metadata FROM authorization_audit_events WHERE event_type = :t"),
            {"t": event_type},
        ).fetchall()


class TestAuditTrail:
    def test_enable_produces_audit_entry(self, client, sent_emails, db_engine):
        _, _, project = setup_project(client, sent_emails, "audit-enable")
        enable(client, project["id"])
        rows = _audit_rows(db_engine, "agent_enabled")
        assert len(rows) == 1

    def test_disable_produces_audit_entry(self, client, sent_emails, db_engine):
        _, _, project = setup_project(client, sent_emails, "audit-disable")
        enable(client, project["id"])
        client.patch(f"/projects/{project['id']}/agents/enablements/idea-analyst", json={"enabled": False})
        rows = _audit_rows(db_engine, "agent_disabled")
        assert len(rows) == 1

    def test_run_start_produces_audit_entry(self, client, sent_emails, db_engine):
        _, _, project = setup_project(client, sent_emails, "audit-run")
        enable(client, project["id"])
        client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        )
        rows = _audit_rows(db_engine, "agent_run_started")
        assert len(rows) == 1
