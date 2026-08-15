import sqlalchemy as sa

from tests.integrations.github.conftest import connect_and_link, setup_project_with_task


def _audit_rows(db_engine, event_type: str) -> list:
    with db_engine.begin() as conn:
        return conn.execute(
            sa.text("SELECT event_type, event_metadata FROM authorization_audit_events WHERE event_type = :t"),
            {"t": event_type},
        ).fetchall()


class TestAuditTrail:
    def test_connect_and_link_produce_audit_entries(self, client, sent_emails, monkeypatch, db_engine):
        org, _, project, _task = setup_project_with_task(client, sent_emails, "audit")
        connect_and_link(client, org["id"], project["id"], monkeypatch)

        assert len(_audit_rows(db_engine, "github_connection_created")) == 1
        assert len(_audit_rows(db_engine, "github_repository_linked")) == 1

    def test_revoke_produces_audit_entry(self, client, sent_emails, monkeypatch, db_engine):
        org, _, project, _task = setup_project_with_task(client, sent_emails, "audit-revoke")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        client.delete(f"/organizations/{org['id']}/integrations/github/connection")
        assert len(_audit_rows(db_engine, "github_connection_revoked")) == 1
