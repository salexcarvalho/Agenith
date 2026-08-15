"""Push delivery outcome is distinguishable from email/in-app, inspectable without exposing push
provider credentials (feature 020, FR-009, User Story 3 scenario 3)."""
import sqlalchemy as sa

from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import setup_project, user_id_of


class TestDeliveryAudit:
    def test_push_and_email_outcomes_are_separately_recorded_and_distinguishable(
        self, client, sent_emails, sent_pushes, db_engine
    ):
        _org, _ws, project = setup_project(client, sent_emails, "push-audit")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-audit-a"})

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-audit-1", project_id=project["id"],
            )
        finally:
            db.close()

        with db_engine.begin() as conn:
            rows = conn.execute(
                sa.text(
                    "SELECT channel, status FROM notification_deliveries WHERE notification_id = :id ORDER BY channel"
                ),
                {"id": str(notification.id)},
            ).fetchall()

        channels = {r[0] for r in rows}
        assert channels == {"email", "push"}
        assert all(r[1] == "sent" for r in rows)

    def test_push_failure_reason_never_exposes_adapter_credentials(
        self, client, sent_emails, sent_pushes, db_engine
    ):
        _org, _ws, project = setup_project(client, sent_emails, "push-audit-secrets")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-audit-secret"})
        sent_pushes.fail_tokens.add("tok-audit-secret")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-audit-secrets-1", project_id=project["id"],
            )
        finally:
            db.close()

        with db_engine.begin() as conn:
            row = conn.execute(
                sa.text(
                    "SELECT failure_reason FROM notification_deliveries "
                    "WHERE notification_id = :id AND channel = 'push'"
                ),
                {"id": str(notification.id)},
            ).fetchone()

        assert row[0] is not None
        for secret_marker in ("apikey", "api_key", "keyfile", "bearer", "token=", "APPRISE_PUSH_URL"):
            assert secret_marker.lower() not in row[0].lower()
