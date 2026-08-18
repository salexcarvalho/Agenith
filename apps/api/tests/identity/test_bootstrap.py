from fastapi.testclient import TestClient
from sqlalchemy import text


def test_bootstrap_admin_creates_verified_user(client: TestClient, db_engine, monkeypatch) -> None:
    """Feature 028 — with the env vars set, the startup hook provisions the initial admin
    email-verified (so login works without the removed register flow), then logs in."""
    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", "bootstrap@example.com")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "B00tstrap!Pass")

    with TestClient(client.app) as client_with_lifespan:
        with db_engine.connect() as conn:
            row = conn.execute(
                text("SELECT email_verified_at FROM users WHERE email = :email"),
                {"email": "bootstrap@example.com"},
            ).fetchone()
        assert row is not None
        assert row.email_verified_at is not None

        response = client_with_lifespan.post(
            "/auth/login",
            json={"email": "bootstrap@example.com", "password": "B00tstrap!Pass"},
        )
        assert response.status_code == 200


def test_bootstrap_admin_does_not_rewrite_existing_user(
    client: TestClient, db_engine, monkeypatch
) -> None:
    """Feature 028 — idempotent: if the user already exists, startup leaves it untouched
    (never re-hashes the password)."""
    with client:
        response = client.post(
            "/auth/register",
            json={"email": "existing@example.com", "password": "Str0ng!Pass"},
        )
        assert response.status_code == 201

    monkeypatch.setenv("BOOTSTRAP_ADMIN_EMAIL", "existing@example.com")
    monkeypatch.setenv("BOOTSTRAP_ADMIN_PASSWORD", "Different!Pass123")

    with TestClient(client.app) as client_with_lifespan:
        # The bootstrap must NOT have reset the password: its candidate password is rejected,
        # while the original one is still recognized (403 = unverified account, not bad creds).
        wrong = client_with_lifespan.post(
            "/auth/login",
            json={"email": "existing@example.com", "password": "Different!Pass123"},
        )
        assert wrong.status_code == 401

        original = client_with_lifespan.post(
            "/auth/login",
            json={"email": "existing@example.com", "password": "Str0ng!Pass"},
        )
        assert original.status_code == 403