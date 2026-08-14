from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import text


def _register_verify_login(client: TestClient, sent_emails: list[dict], email: str) -> TestClient:
    client.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})
    return client


def test_login_success_sets_cookie_and_token(client: TestClient, sent_emails: list[dict]) -> None:
    _register_verify_login(client, sent_emails, "login1@example.com")

    response = client.post(
        "/auth/login", json={"email": "login1@example.com", "password": "Str0ng!Pass"}
    )
    assert response.status_code == 200
    assert "agenith_session" in response.cookies
    body = response.json()
    assert body["status"] == "ok"
    assert "session_token" in body


def test_login_wrong_password_generic_error(client: TestClient, sent_emails: list[dict]) -> None:
    _register_verify_login(client, sent_emails, "login2@example.com")

    response = client.post(
        "/auth/login", json={"email": "login2@example.com", "password": "WrongPassword1!"}
    )
    assert response.status_code == 401
    assert response.json()["detail"]["error"]["code"] == "invalid_credentials"


def test_login_unverified_account_denied(client: TestClient, sent_emails: list[dict]) -> None:
    client.post(
        "/auth/register", json={"email": "login3@example.com", "password": "Str0ng!Pass"}
    )

    response = client.post(
        "/auth/login", json={"email": "login3@example.com", "password": "Str0ng!Pass"}
    )
    assert response.status_code == 403
    assert response.json()["detail"]["error"]["code"] == "email_not_verified"


def test_logout_invalidates_current_session(client: TestClient, sent_emails: list[dict]) -> None:
    _register_verify_login(client, sent_emails, "login4@example.com")
    login_response = client.post(
        "/auth/login", json={"email": "login4@example.com", "password": "Str0ng!Pass"}
    )
    csrf_token = login_response.json()["csrf_token"]

    logout_response = client.post("/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert logout_response.status_code == 200

    sessions_response = client.get("/auth/sessions")
    assert sessions_response.status_code == 401


def test_logout_without_csrf_header_is_rejected(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify_login(client, sent_emails, "login4b@example.com")
    client.post("/auth/login", json={"email": "login4b@example.com", "password": "Str0ng!Pass"})

    logout_response = client.post("/auth/logout")
    assert logout_response.status_code == 403
    assert logout_response.json()["detail"]["error"]["code"] == "csrf_token_invalid"


def test_logout_all_invalidates_every_session(client: TestClient, sent_emails: list[dict]) -> None:
    _register_verify_login(client, sent_emails, "login5@example.com")
    creds = {"email": "login5@example.com", "password": "Str0ng!Pass"}

    client_a = client
    csrf_token = client_a.post("/auth/login", json=creds).json()["csrf_token"]

    client_b = TestClient(client.app, base_url="https://testserver")
    client_b.post("/auth/login", json=creds)

    logout_all_response = client_a.post(
        "/auth/logout-all", headers={"X-CSRF-Token": csrf_token}
    )
    assert logout_all_response.status_code == 200

    assert client_b.get("/auth/sessions").status_code == 401


def test_session_idle_beyond_24h_is_expired(
    client: TestClient, sent_emails: list[dict], db_engine
) -> None:
    _register_verify_login(client, sent_emails, "login6@example.com")
    client.post("/auth/login", json={"email": "login6@example.com", "password": "Str0ng!Pass"})

    stale_time = datetime.now(UTC) - timedelta(hours=25)
    with db_engine.begin() as conn:
        conn.execute(
            text("UPDATE sessions SET last_used_at = :ts"),
            {"ts": stale_time},
        )

    response = client.get("/auth/sessions")
    assert response.status_code == 401
