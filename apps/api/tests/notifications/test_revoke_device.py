from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import register_and_login, setup_project, user_id_of


class TestRevokeDevice:
    def test_sign_out_revokes_the_device_registration(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-revoke-a@example.com")
        device = client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-rev-a"}).json()

        resp = client.delete(f"/notifications/devices/{device['id']}")
        assert resp.status_code == 200, resp.text
        assert resp.json()["status"] == "revoked"
        assert resp.json()["revoked_at"] is not None

    def test_revoking_someone_elses_device_is_404(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-revoke-owner@example.com")
        device = client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-rev-owner"}).json()

        from tests.notifications.conftest import new_client_for

        outsider = new_client_for(client, sent_emails, "notif-revoke-outsider@example.com")
        resp = outsider.delete(f"/notifications/devices/{device['id']}")
        assert resp.status_code == 404

    def test_revoked_device_receives_zero_pushes_for_subsequent_events(self, client, sent_emails, sent_pushes):
        _org, _ws, project = setup_project(client, sent_emails, "revoke-no-push")
        device = client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-rev-b"}).json()
        client.delete(f"/notifications/devices/{device['id']}")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="revoke-no-push-1", project_id=project["id"],
            )
        finally:
            db.close()

        assert sent_pushes == []
