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
