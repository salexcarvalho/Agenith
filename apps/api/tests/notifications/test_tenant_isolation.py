from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import new_client_for, setup_project, user_id_of


class TestTenantIsolation:
    def test_uninvolved_user_inbox_does_not_show_others_notification(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "isolation")
        invitee = new_client_for(client, sent_emails, "notif-isolation-invitee@example.com")
        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(user_id_of(invitee)), "suggested_role": "MEMBER"},
        )

        # A fresh registration produces its own email_verification_requested notification for
        # THAT user (register.py, T025 wiring) — expected, and belongs to them. What must be
        # absent is the OTHER user's invitation-related notification.
        uninvolved = new_client_for(client, sent_emails, "notif-uninvolved@example.com")
        event_types = {n["event_type"] for n in uninvolved.get("/notifications").json()}
        assert "invitation_pending_approval" not in event_types

    def test_mark_read_on_someone_elses_notification_is_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "isolation-read")
        invitee = new_client_for(client, sent_emails, "notif-isolation-read-invitee@example.com")
        client.post(
            f"/projects/{project['id']}/invitations",
            json={"invitee_user_id": str(user_id_of(invitee)), "suggested_role": "MEMBER"},
        )
        notification = client.get("/notifications").json()[0]

        uninvolved = new_client_for(client, sent_emails, "notif-uninvolved2@example.com")
        resp = uninvolved.post(f"/notifications/{notification['id']}/read")
        assert resp.status_code == 404

    def test_user_without_project_access_receives_zero_push_for_that_projects_events(
        self, client, sent_emails, sent_pushes
    ):
        """FR-013, CHK007: access is re-evaluated at send time, not cached from event time — a
        user with a registered device but no membership in the event's Project gets zero push."""
        _org, _ws, project = setup_project(client, sent_emails, "push-isolation")
        outsider = new_client_for(client, sent_emails, "push-isolation-outsider@example.com")
        outsider.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-isolation-outsider"})

        outsider_id = user_id_of(outsider)
        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=outsider_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-isolation-1", project_id=project["id"],
            )
        finally:
            db.close()

        assert sent_pushes == []
