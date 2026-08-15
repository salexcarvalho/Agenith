import sqlalchemy as sa

from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import setup_project, user_id_of


def _device_status(device_id: str) -> str:
    with deps_module._engine.begin() as conn:
        row = conn.execute(
            sa.text("SELECT status FROM device_registrations WHERE id = :id"), {"id": device_id}
        ).fetchone()
        return row[0]


class TestTokenInvalidation:
    def test_invalid_token_failure_marks_registration_invalid(self, client, sent_emails, sent_pushes):
        _org, _ws, project = setup_project(client, sent_emails, "push-invalidate")
        device = client.post(
            "/notifications/devices", json={"platform": "ios", "push_token": "tok-invalidate-a"}
        ).json()
        sent_pushes.invalid_tokens.add("tok-invalidate-a")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-invalidate-1", project_id=project["id"],
            )
        finally:
            db.close()

        assert _device_status(device["id"]) == "invalid"

    def test_subsequent_send_skips_invalid_registration_no_retry(self, client, sent_emails, sent_pushes):
        _org, _ws, project = setup_project(client, sent_emails, "push-skip-invalid")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-skip-invalid"})
        sent_pushes.invalid_tokens.add("tok-skip-invalid")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-skip-1", project_id=project["id"],
            )
        finally:
            db.close()
        assert len(sent_pushes) == 1  # first attempt, marks invalid

        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-skip-2", project_id=project["id"],
            )
        finally:
            db.close()
        assert len(sent_pushes) == 1  # no second attempt against the now-invalid registration

    def test_generic_transient_failure_does_not_invalidate_registration(self, client, sent_emails, sent_pushes):
        _org, _ws, project = setup_project(client, sent_emails, "push-transient")
        device = client.post(
            "/notifications/devices", json={"platform": "ios", "push_token": "tok-transient"}
        ).json()
        sent_pushes.fail_tokens.add("tok-transient")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-transient-1", project_id=project["id"],
            )
        finally:
            db.close()

        assert _device_status(device["id"]) == "active"
