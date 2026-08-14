from fastapi.testclient import TestClient


def _register_verify(client: TestClient, sent_emails: list[dict], email: str) -> None:
    client.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})
    sent_emails.clear()


def test_reset_request_identical_response_known_vs_unknown_email(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "reset1@example.com")

    known = client.post("/auth/password-reset/request", json={"email": "reset1@example.com"})
    unknown = client.post(
        "/auth/password-reset/request", json={"email": "never-registered@example.com"}
    )

    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json() == {"status": "ok"}
    # Only the known account should have triggered an email.
    assert len(sent_emails) == 1
    assert sent_emails[0]["to"] == "reset1@example.com"


def test_reset_confirm_success_old_password_fails_new_succeeds(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "reset2@example.com")

    client.post("/auth/password-reset/request", json={"email": "reset2@example.com"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()

    confirm = client.post(
        "/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewStr0ng!Pass"},
    )
    assert confirm.status_code == 200

    old_login = client.post(
        "/auth/login", json={"email": "reset2@example.com", "password": "Str0ng!Pass"}
    )
    assert old_login.status_code == 401

    new_login = client.post(
        "/auth/login", json={"email": "reset2@example.com", "password": "NewStr0ng!Pass"}
    )
    assert new_login.status_code == 200


def test_reset_confirm_invalidates_pre_existing_sessions(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "reset3@example.com")
    client.post(
        "/auth/login", json={"email": "reset3@example.com", "password": "Str0ng!Pass"}
    )

    client.post("/auth/password-reset/request", json={"email": "reset3@example.com"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post(
        "/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewStr0ng!Pass"},
    )

    response = client.get("/auth/sessions")
    assert response.status_code == 401


def test_reset_confirm_rejects_expired_or_used_token(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "reset4@example.com")

    client.post("/auth/password-reset/request", json={"email": "reset4@example.com"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()

    first = client.post(
        "/auth/password-reset/confirm",
        json={"token": token, "new_password": "NewStr0ng!Pass"},
    )
    assert first.status_code == 200

    second = client.post(
        "/auth/password-reset/confirm",
        json={"token": token, "new_password": "AnotherStr0ng!Pass"},
    )
    assert second.status_code == 400
    assert second.json()["detail"]["error"]["code"] == "token_invalid"


def test_reset_confirm_rejects_policy_violating_new_password(
    client: TestClient, sent_emails: list[dict]
) -> None:
    _register_verify(client, sent_emails, "reset5@example.com")

    client.post("/auth/password-reset/request", json={"email": "reset5@example.com"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()

    response = client.post(
        "/auth/password-reset/confirm",
        json={"token": token, "new_password": "weak"},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["error"]["code"] == "password_policy_violation"
