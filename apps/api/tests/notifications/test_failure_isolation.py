import sqlalchemy as sa

from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import setup_project, user_id_of


def _email_delivery_status(db_engine, notification_id) -> str:
    with db_engine.begin() as conn:
        row = conn.execute(
            sa.text(
                "SELECT status FROM notification_deliveries WHERE notification_id = :id AND channel = 'email'"
            ),
            {"id": str(notification_id)},
        ).fetchone()
        return row[0]


class TestFailureIsolation:
    def test_push_failure_leaves_in_app_and_email_unaffected(
        self, client, sent_emails, sent_pushes, db_engine
    ):
        _org, _ws, project = setup_project(client, sent_emails, "push-fail-isolation")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-fail-a"})
        sent_pushes.fail_tokens.add("tok-fail-a")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-fail-1", project_id=project["id"],
            )
        finally:
            db.close()

        # In-app notification exists.
        notifications = client.get("/notifications").json()
        assert any(n["id"] == str(notification.id) for n in notifications)
        # Email delivery unaffected (still sent).
        assert _email_delivery_status(db_engine, notification.id) == "sent"
        assert len(sent_emails) == 1

    def test_partial_multi_device_failure_does_not_affect_other_device_or_other_channels(
        self, client, sent_emails, sent_pushes, db_engine
    ):
        _org, _ws, project = setup_project(client, sent_emails, "push-partial-fail")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-partial-good"})
        client.post("/notifications/devices", json={"platform": "android", "push_token": "tok-partial-bad"})
        sent_pushes.fail_tokens.add("tok-partial-bad")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-partial-1", project_id=project["id"],
            )
        finally:
            db.close()

        with db_engine.begin() as conn:
            rows = conn.execute(
                sa.text(
                    "SELECT status FROM notification_deliveries WHERE notification_id = :id AND channel = 'push' "
                    "ORDER BY status"
                ),
                {"id": str(notification.id)},
            ).fetchall()
        assert sorted(r[0] for r in rows) == ["failed", "sent"]
        assert _email_delivery_status(db_engine, notification.id) == "sent"
