import sqlalchemy as sa

from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import setup_project, user_id_of


def _push_delivery_rows(db_engine, notification_id) -> list:
    with db_engine.begin() as conn:
        return conn.execute(
            sa.text(
                "SELECT status, device_registration_id FROM notification_deliveries "
                "WHERE notification_id = :id AND channel = 'push'"
            ),
            {"id": str(notification_id)},
        ).fetchall()


class TestSendPushNotification:
    def test_valid_registration_and_enabled_preference_sends_push_alongside_in_app(
        self, client, sent_emails, sent_pushes, db_engine
    ):
        _org, _ws, project = setup_project(client, sent_emails, "push-send")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-send-a"})

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-send-1", project_id=project["id"],
            )
        finally:
            db.close()

        assert len(sent_pushes) == 1
        assert sent_pushes[0]["push_token"] == "tok-send-a"

        # In-app notification unaffected/alongside.
        notifications = client.get("/notifications").json()
        assert any(n["id"] == str(notification.id) for n in notifications)

        rows = _push_delivery_rows(db_engine, notification.id)
        assert len(rows) == 1
        assert rows[0][0] == "sent"

    def test_multi_device_fan_out_one_delivery_row_per_active_device(self, client, sent_emails, sent_pushes, db_engine):
        _org, _ws, project = setup_project(client, sent_emails, "push-fanout")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-fanout-1"})
        client.post("/notifications/devices", json={"platform": "android", "push_token": "tok-fanout-2"})

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-fanout-1", project_id=project["id"],
            )
        finally:
            db.close()

        assert len(sent_pushes) == 2
        rows = _push_delivery_rows(db_engine, notification.id)
        assert len(rows) == 2
        device_ids = {str(r[1]) for r in rows}
        assert len(device_ids) == 2  # two distinct device_registration_ids — real fan-out, not one shared row
