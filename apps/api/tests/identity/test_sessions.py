from fastapi.testclient import TestClient


def _register_verify(client: TestClient, sent_emails: list[dict], email: str) -> None:
    client.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})


def test_list_sessions_shows_both_devices_with_is_current(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "sess1@example.com")
    creds = {"email": "sess1@example.com", "password": "Str0ng!Pass"}

    client_a = client
    client_a.post("/auth/login", json=creds)

    client_b = TestClient(client.app, base_url="https://testserver")
    client_b.post("/auth/login", json=creds)

    response = client_a.get("/auth/sessions")
    assert response.status_code == 200
    sessions = response.json()["sessions"]
    assert len(sessions) == 2
    current_flags = [s["is_current"] for s in sessions]
    assert current_flags.count(True) == 1


def test_revoke_non_current_session_only_affects_that_session(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "sess2@example.com")
    creds = {"email": "sess2@example.com", "password": "Str0ng!Pass"}

    client_a = client
    login_response = client_a.post("/auth/login", json=creds)
    csrf_token = login_response.json()["csrf_token"]

    client_b = TestClient(client.app, base_url="https://testserver")
    client_b.post("/auth/login", json=creds)

    listing = client_a.get("/auth/sessions").json()["sessions"]
    non_current = next(s["id"] for s in listing if not s["is_current"])

    revoke_response = client_a.delete(
        f"/auth/sessions/{non_current}", headers={"X-CSRF-Token": csrf_token}
    )
    assert revoke_response.status_code == 200

    assert client_b.get("/auth/sessions").status_code == 401
    assert client_a.get("/auth/sessions").status_code == 200


def test_revoke_current_session_logs_out_caller(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "sess3@example.com")
    login_response = client.post(
        "/auth/login", json={"email": "sess3@example.com", "password": "Str0ng!Pass"}
    )
    csrf_token = login_response.json()["csrf_token"]

    listing = client.get("/auth/sessions").json()["sessions"]
    current_id = next(s["id"] for s in listing if s["is_current"])

    revoke_response = client.delete(
        f"/auth/sessions/{current_id}", headers={"X-CSRF-Token": csrf_token}
    )
    assert revoke_response.status_code == 200

    assert client.get("/auth/sessions").status_code == 401


def test_revoke_rejects_cross_user_session(client: TestClient, sent_emails: list[dict]) -> None:
    _register_verify(client, sent_emails, "sess4a@example.com")
    _register_verify(client, sent_emails, "sess4b@example.com")

    client_a = client
    client_a.post(
        "/auth/login", json={"email": "sess4a@example.com", "password": "Str0ng!Pass"}
    )
    a_session_id = client_a.get("/auth/sessions").json()["sessions"][0]["id"]

    client_b = TestClient(client.app, base_url="https://testserver")
    b_login_response = client_b.post(
        "/auth/login", json={"email": "sess4b@example.com", "password": "Str0ng!Pass"}
    )
    b_csrf_token = b_login_response.json()["csrf_token"]

    cross_user_revoke = client_b.delete(
        f"/auth/sessions/{a_session_id}", headers={"X-CSRF-Token": b_csrf_token}
    )
    assert cross_user_revoke.status_code in (403, 404)

    # The target session (belonging to user A) must remain active.
    assert client_a.get("/auth/sessions").status_code == 200


def test_revoke_without_csrf_header_is_rejected(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "sess5@example.com")
    client.post(
        "/auth/login", json={"email": "sess5@example.com", "password": "Str0ng!Pass"}
    )
    listing = client.get("/auth/sessions").json()["sessions"]
    current_id = listing[0]["id"]

    response = client.delete(f"/auth/sessions/{current_id}")
    assert response.status_code == 403
    assert response.json()["detail"]["error"]["code"] == "csrf_token_invalid"
