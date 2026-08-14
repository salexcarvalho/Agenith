from fastapi.testclient import TestClient
from sqlalchemy import text


def test_full_happy_path_produces_exactly_one_audit_event_per_action(
    client: TestClient, sent_emails: list[dict], db_engine
) -> None:
    """SC-004: register -> verify -> login -> reset -> logout, each action produces
    exactly one AuthAuditEvent row, zero gaps."""
    email = "audit@example.com"

    client.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    verify_token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": verify_token})

    client.post("/auth/login", json={"email": email, "password": "Str0ng!Pass"})

    client.post("/auth/password-reset/request", json={"email": email})
    reset_token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post(
        "/auth/password-reset/confirm",
        json={"token": reset_token, "new_password": "NewStr0ng!Pass"},
    )

    final_login = client.post("/auth/login", json={"email": email, "password": "NewStr0ng!Pass"})
    csrf_token = final_login.json()["csrf_token"]
    client.post("/auth/logout", headers={"X-CSRF-Token": csrf_token})

    with db_engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT event_type FROM auth_audit_events ae "
                "JOIN users u ON u.id = ae.user_id WHERE u.email = :email "
                "ORDER BY ae.occurred_at"
            ),
            {"email": email},
        ).fetchall()

    event_types = [row.event_type for row in rows]

    assert event_types.count("registration") == 1
    assert event_types.count("login_success") == 2
    assert event_types.count("password_reset_requested") == 1
    assert event_types.count("password_reset_completed") == 1
    assert event_types.count("logout") == 1
    assert event_types.count("login_failure") == 0
