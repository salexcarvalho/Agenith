"""Integration tests for GET/PUT /users/me/preferences (feature 005, T026)."""
from fastapi.testclient import TestClient


def _register_verify_login(client: TestClient, sent_emails: list[dict], email: str) -> TestClient:
    client.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})
    sent_emails.clear()
    client.post("/auth/login", json={"email": email, "password": "Str0ng!Pass"})
    return client


def test_get_preferences_returns_defaults_when_no_row_exists(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify_login(client, sent_emails, "prefs-get1@example.com")

    resp = client.get("/users/me/preferences")
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body == {"locale": "en-US", "theme": "system"}


def test_put_preferences_creates_row_and_persists(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify_login(client, sent_emails, "prefs-put1@example.com")

    put_resp = client.put("/users/me/preferences", json={"locale": "pt-BR", "theme": "dark"})
    assert put_resp.status_code == 200, put_resp.text
    assert put_resp.json() == {"locale": "pt-BR", "theme": "dark"}

    get_resp = client.get("/users/me/preferences")
    assert get_resp.status_code == 200
    assert get_resp.json() == {"locale": "pt-BR", "theme": "dark"}


def test_put_preferences_partial_update_preserves_other_field(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify_login(client, sent_emails, "prefs-put2@example.com")

    client.put("/users/me/preferences", json={"locale": "pt-BR", "theme": "dark"})

    resp = client.put("/users/me/preferences", json={"theme": "light"})
    assert resp.status_code == 200, resp.text
    assert resp.json() == {"locale": "pt-BR", "theme": "light"}


def test_put_preferences_invalid_locale_rejected(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify_login(client, sent_emails, "prefs-put3@example.com")

    resp = client.put("/users/me/preferences", json={"locale": "fr-FR"})
    assert resp.status_code == 422, resp.text


def test_put_preferences_invalid_theme_rejected(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify_login(client, sent_emails, "prefs-put4@example.com")

    resp = client.put("/users/me/preferences", json={"theme": "solarized"})
    assert resp.status_code == 422, resp.text


def test_preferences_endpoints_require_authentication(client: TestClient) -> None:
    get_resp = client.get("/users/me/preferences")
    assert get_resp.status_code == 401

    put_resp = client.put("/users/me/preferences", json={"locale": "pt-BR"})
    assert put_resp.status_code == 401
