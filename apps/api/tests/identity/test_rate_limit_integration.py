from fastapi.testclient import TestClient
from sqlalchemy import text


def test_sixth_failed_login_is_rate_limited_and_audited(
    client: TestClient, sent_emails: list[dict], db_engine
) -> None:
    client.post(
        "/auth/register", json={"email": "rl1@example.com", "password": "Str0ng!Pass"}
    )
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})

    last_response = None
    for _ in range(6):
        last_response = client.post(
            "/auth/login", json={"email": "rl1@example.com", "password": "wrong"}
        )

    assert last_response.status_code == 429
    assert last_response.json()["detail"]["error"]["code"] == "rate_limited"
    assert "Retry-After" in last_response.headers

    with db_engine.connect() as conn:
        rows = conn.execute(
            text("SELECT event_type FROM auth_audit_events WHERE event_type = 'rate_limit_blocked'")
        ).fetchall()
    assert len(rows) == 1


def test_repeated_successful_logins_are_not_rate_limited(
    client: TestClient, sent_emails: list[dict]
) -> None:
    """Regression: the login limiter used to count every attempt, successful ones included,
    so signing in on a handful of devices inside one 15-minute window locked the account out
    (found by running specs/002-identity-authentication/quickstart.md against a live stack)."""
    client.post("/auth/register", json={"email": "rl2@example.com", "password": "Str0ng!Pass"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})

    for _ in range(8):
        response = client.post(
            "/auth/login", json={"email": "rl2@example.com", "password": "Str0ng!Pass"}
        )
        assert response.status_code == 200, response.json()


def test_a_success_clears_earlier_failures(client: TestClient, sent_emails: list[dict]) -> None:
    client.post("/auth/register", json={"email": "rl3@example.com", "password": "Str0ng!Pass"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})

    for _ in range(4):
        assert (
            client.post(
                "/auth/login", json={"email": "rl3@example.com", "password": "wrong"}
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/auth/login", json={"email": "rl3@example.com", "password": "Str0ng!Pass"}
        ).status_code
        == 200
    )
    # The window is clear again: a fresh run of failures is needed to reach the block.
    for _ in range(5):
        assert (
            client.post(
                "/auth/login", json={"email": "rl3@example.com", "password": "wrong"}
            ).status_code
            == 401
        )
    assert (
        client.post(
            "/auth/login", json={"email": "rl3@example.com", "password": "wrong"}
        ).status_code
        == 429
    )
