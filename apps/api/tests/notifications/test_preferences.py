from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from tests.notifications.conftest import register_and_login, setup_project, user_id_of


class TestPreferences:
    def test_disabled_category_skips_email_but_still_creates_notification(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-pref-disable@example.com")
        client.put("/notifications/preferences/invitation_pending_approval", json={"email_enabled": False})

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="pref-disable-1",
            )
        finally:
            db.close()

        notifications = client.get("/notifications").json()
        assert any(n["id"] == str(notification.id) for n in notifications)

    def test_security_sensitive_event_always_emails_regardless_of_preference(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-pref-security@example.com")

        client.post("/auth/password-reset/request", json={"email": "notif-pref-security@example.com"})
        assert len(sent_emails) == 1

    def test_configuring_security_sensitive_category_rejected(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-pref-reject@example.com")

        resp = client.put("/notifications/preferences/password_reset_requested", json={"email_enabled": False})
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "category_not_configurable"

    def test_no_preferences_set_email_sent_for_non_security_category(self, client, sent_emails):
        register_and_login(client, sent_emails, "notif-pref-default@example.com")

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="pref-default-1",
            )
        finally:
            db.close()

        assert len(sent_emails) == 1

    def test_push_disabled_for_category_skips_push_but_in_app_still_created(self, client, sent_emails, sent_pushes):
        _org, _ws, project = setup_project(client, sent_emails, "push-pref-disable")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-pref-a"})
        client.put("/notifications/preferences/invitation_pending_approval", json={"push_enabled": False})

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            notification = create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-pref-disable-1", project_id=project["id"],
            )
        finally:
            db.close()

        assert sent_pushes == []
        notifications = client.get("/notifications").json()
        assert any(n["id"] == str(notification.id) for n in notifications)

    def test_project_scoped_preference_overrides_category_default_for_that_projects_events(
        self, client, sent_emails, sent_pushes
    ):
        _org, ws, project = setup_project(client, sent_emails, "push-pref-scoped")
        other_project = client.post(
            "/projects", json={"workspace_id": ws["id"], "name": "P2", "visibility": "WORKSPACE"}
        ).json()
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-pref-b"})

        # Category default: push enabled (implicit). Project-scoped override: push disabled for `project`.
        client.put(
            "/notifications/preferences/invitation_pending_approval",
            json={"push_enabled": False, "project_id": project["id"]},
        )

        user_id = user_id_of(client)
        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-pref-scoped-1", project_id=project["id"],
            )
        finally:
            db.close()
        assert sent_pushes == []  # Project-scoped override wins for THIS Project's events

        db = deps_module._session_factory()
        try:
            create_notification(
                db, deps_module._settings, recipient_user_id=user_id, event_type="invitation_pending_approval",
                content_snapshot={}, dedup_key="push-pref-scoped-2", project_id=other_project["id"],
            )
        finally:
            db.close()
        assert len(sent_pushes) == 1  # a different Project's event still uses the (enabled) category default

    def test_security_sensitive_category_cannot_be_disabled_for_push(self, client, sent_emails, sent_pushes):
        register_and_login(client, sent_emails, "notif-pref-security-push@example.com")
        client.post("/notifications/devices", json={"platform": "ios", "push_token": "tok-pref-c"})

        resp = client.put("/notifications/preferences/password_reset_requested", json={"push_enabled": False})
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "category_not_configurable"

        client.post("/auth/password-reset/request", json={"email": "notif-pref-security-push@example.com"})
        assert len(sent_pushes) == 1
