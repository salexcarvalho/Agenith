"""Unit test confirming a mock adapter satisfying PushNotificationPort can be substituted with
zero changes to calling code (feature 020, FR-004a, CHK002)."""
from agenith.identity.api import dependencies as deps_module
from agenith.notifications.infrastructure.repository import NotificationRepository
from agenith.notifications.push_port import PushSendResult
from tests.notifications.conftest import register_and_login, user_id_of


class _RecordingPort:
    """A fake satisfying PushNotificationPort structurally (duck-typed Protocol) — the whole
    point of the port is that send_push_notification.py never imports or depends on this class
    or on AppriseNotificationAdapter's concrete type."""

    def __init__(self):
        self.calls = []

    def send_push(self, push_token, title, body, deep_link):
        self.calls.append((push_token, title, body, deep_link))
        return PushSendResult.SENT


class TestPushPortContract:
    def test_send_push_notification_accepts_any_port_implementation(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-port-contract@example.com")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-port"})

        user_id = user_id_of(client)
        fake_port = _RecordingPort()

        from agenith.notifications.application.send_push_notification import send_push_notification

        db = deps_module._session_factory()
        try:
            notification = NotificationRepository(db).create_notification(
                recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="port-contract-1",
            )
            send_push_notification(
                db, deps_module._settings, notification_id=notification.id, recipient_user_id=user_id,
                event_type="invitation_pending_approval", project_id=None, title="T", body="B",
                deep_link={"entity_type": "idea", "entity_id": "x"}, push_adapter=fake_port,
            )
        finally:
            db.close()

        assert fake_port.calls == [("tok-port", "T", "B", {"entity_type": "idea", "entity_id": "x"})]
