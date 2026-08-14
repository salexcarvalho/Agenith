from fastapi.testclient import TestClient
from sqlalchemy import text


def test_register_success(client: TestClient, db_engine) -> None:
    response = client.post(
        "/auth/register",
        json={"email": "newuser@example.com", "password": "Str0ng!Pass"},
    )
    assert response.status_code == 201
    body = response.json()
    assert body == {"status": "registered", "verification_required": True}

    with db_engine.connect() as conn:
        row = conn.execute(
            text("SELECT email_verified_at FROM users WHERE email = :email"),
            {"email": "newuser@example.com"},
        ).fetchone()
    assert row is not None
    assert row.email_verified_at is None


def test_register_password_policy_violation(client: TestClient) -> None:
    response = client.post(
        "/auth/register",
        json={"email": "weak@example.com", "password": "weak"},
    )
    assert response.status_code == 422
    body = response.json()
    assert body["detail"]["error"]["code"] == "password_policy_violation"
    assert "min_length_8" in body["detail"]["error"]["rules"]


def test_register_duplicate_email_is_not_enumerable(client: TestClient) -> None:
    first = client.post(
        "/auth/register",
        json={"email": "dup@example.com", "password": "Str0ng!Pass"},
    )
    second = client.post(
        "/auth/register",
        json={"email": "dup@example.com", "password": "AnotherStr0ng!Pass"},
    )

    assert first.status_code == second.status_code == 201
    assert first.json() == second.json()
