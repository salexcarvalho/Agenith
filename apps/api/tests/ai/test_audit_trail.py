import sqlalchemy as sa

from tests.ai.conftest import VALID_KEYS, setup_org


def _audit_rows(db_engine, event_type: str) -> list:
    with db_engine.begin() as conn:
        rows = conn.execute(
            sa.text(
                "SELECT event_type, event_metadata FROM authorization_audit_events "
                "WHERE event_type = :event_type"
            ),
            {"event_type": event_type},
        ).fetchall()
    return rows


class TestAuditTrail:
    def test_configure_credential_produces_audit_entry_without_raw_value(self, client, sent_emails, db_engine):
        org = setup_org(client, sent_emails, "audit-configure")
        api_key = VALID_KEYS["openai"]

        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential", json={"api_key": api_key}
        )

        rows = _audit_rows(db_engine, "ai_credential_configured")
        assert len(rows) == 1
        assert api_key not in str(rows[0].event_metadata)

    def test_rotate_produces_distinct_audit_entry(self, client, sent_emails, db_engine):
        org = setup_org(client, sent_emails, "audit-rotate")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": "sk-" + "b" * 30},
        )

        assert len(_audit_rows(db_engine, "ai_credential_configured")) == 1
        assert len(_audit_rows(db_engine, "ai_credential_rotated")) == 1

    def test_remove_produces_audit_entry(self, client, sent_emails, db_engine):
        org = setup_org(client, sent_emails, "audit-remove")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        client.delete(f"/organizations/{org['id']}/ai/providers/openai/credential")

        rows = _audit_rows(db_engine, "ai_credential_removed")
        assert len(rows) == 1

    def test_register_and_enable_model_produce_audit_entries(self, client, sent_emails, db_engine):
        org = setup_org(client, sent_emails, "audit-model")
        client.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        entry = client.post(
            f"/organizations/{org['id']}/ai/catalog",
            json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
        ).json()
        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry['id']}", json={"enabled": True})

        assert len(_audit_rows(db_engine, "ai_model_registered")) == 1
        assert len(_audit_rows(db_engine, "ai_model_enabled")) == 1
