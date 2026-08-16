"""Integration tests for in-session password change (feature 023) —
independent of the forgot-password-by-email flow (feature 002)."""
from tests.tenancy_conftest_shared import register_and_login


def _login_and_get_csrf(client, sent_emails, email: str, password: str = "Str0ng!Pass") -> str:
    register_and_login(client, sent_emails, email)
    login_resp = client.post("/auth/login", json={"email": email, "password": password})
    return login_resp.json()["csrf_token"]


class TestChangePassword:
    def test_change_password_succeeds_and_allows_login_with_new_password(self, client, sent_emails):
        csrf = _login_and_get_csrf(client, sent_emails, "changepw-a@example.com")

        resp = client.post(
            "/auth/change-password",
            json={"current_password": "Str0ng!Pass", "new_password": "Ev3nStr0nger!Pass"},
            headers={"X-CSRF-Token": csrf},
        )
        assert resp.status_code == 200, resp.text

        old_login = client.post(
            "/auth/login", json={"email": "changepw-a@example.com", "password": "Str0ng!Pass"}
        )
        assert old_login.status_code == 401

        new_login = client.post(
            "/auth/login", json={"email": "changepw-a@example.com", "password": "Ev3nStr0nger!Pass"}
        )
        assert new_login.status_code == 200

    def test_wrong_current_password_returns_specific_error(self, client, sent_emails):
        csrf = _login_and_get_csrf(client, sent_emails, "changepw-b@example.com")

        resp = client.post(
            "/auth/change-password",
            json={"current_password": "TotallyWrong!", "new_password": "Ev3nStr0nger!Pass"},
            headers={"X-CSRF-Token": csrf},
        )
        assert resp.status_code == 401, resp.text
        assert resp.json()["detail"]["error"]["code"] == "invalid_current_password"

    def test_new_password_must_meet_policy(self, client, sent_emails):
        csrf = _login_and_get_csrf(client, sent_emails, "changepw-c@example.com")

        resp = client.post(
            "/auth/change-password",
            json={"current_password": "Str0ng!Pass", "new_password": "weak"},
            headers={"X-CSRF-Token": csrf},
        )
        assert resp.status_code == 422, resp.text
        assert resp.json()["detail"]["error"]["code"] == "password_policy_violation"

    def test_change_password_without_csrf_header_is_rejected(self, client, sent_emails):
        _login_and_get_csrf(client, sent_emails, "changepw-d@example.com")

        resp = client.post(
            "/auth/change-password",
            json={"current_password": "Str0ng!Pass", "new_password": "Ev3nStr0nger!Pass"},
        )
        assert resp.status_code == 403
