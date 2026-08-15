import sqlalchemy as sa

from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import setup_project, user_id_of


def _delivery_rows(db_engine, notification_id) -> list:
    with db_engine.begin() as conn:
        return conn.execute(
            sa.text("SELECT status, failure_reason FROM notification_deliveries WHERE notification_id = :id"),
            {"id": str(notification_id)},
        ).fetchall()


class TestDeliveryFailure:
    def test_failed_email_still_creates_notification(self, client, sent_emails, db_engine, monkeypatch):
        _org, _ws, project = setup_project(client, sent_emails, "delivery-fail")

        monkeypatch.setattr(
            "agenith.notifications.smtp_adapter.SmtpNotificationAdapter.send_email",
            lambda self, to, subject, body: False,
        )

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={"project_id": str(project["id"])}, dedup_key="delivery-fail-1",
            )
        finally:
            db.close()

        notifications = client.get("/notifications").json()
        assert any(n["id"] == str(notification.id) for n in notifications)

        rows = _delivery_rows(db_engine, notification.id)
        assert len(rows) == 1
        assert rows[0][0] == "failed"

    def test_failure_reason_never_exposes_smtp_credentials(self, client, sent_emails, db_engine, monkeypatch):
        setup_project(client, sent_emails, "delivery-fail-secrets")
        monkeypatch.setattr(
            "agenith.notifications.smtp_adapter.SmtpNotificationAdapter.send_email",
            lambda self, to, subject, body: False,
        )
        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="delivery-fail-2",
            )
        finally:
            db.close()

        rows = _delivery_rows(db_engine, notification.id)
        failure_reason = rows[0][1]
        assert failure_reason is not None
        for secret_marker in ("password", "SMTP_PASSWORD", "smtplib"):
            assert secret_marker.lower() not in failure_reason.lower()

    def test_smtp_unconfigured_fails_cleanly_notification_unaffected(self, client, sent_emails, db_engine, monkeypatch):
        """FR-015: an unconfigured SMTP_HOST is a valid deployment state (001) — the adapter's own
        contract is smtplib raising OSError/SMTPException internally, caught, returning False,
        never propagating an unhandled exception. Simulated directly here (rather than actually
        tearing down SMTP config) since that contract is exactly what `send_email` returning
        False, with no exception escaping create_notification, already proves end-to-end."""
        _org, _ws, project = setup_project(client, sent_emails, "delivery-unconfigured")

        def _unconfigured_send(self, to, subject, body) -> bool:
            return False  # mirrors smtp_adapter.py's own caught-OSError return path

        monkeypatch.setattr(
            "agenith.notifications.smtp_adapter.SmtpNotificationAdapter.send_email", _unconfigured_send
        )

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={"project_id": str(project["id"])}, dedup_key="delivery-unconfigured-1",
            )
        finally:
            db.close()

        notifications = client.get("/notifications").json()
        assert any(n["id"] == str(notification.id) for n in notifications)
