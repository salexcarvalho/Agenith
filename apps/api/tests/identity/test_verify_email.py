from datetime import UTC, datetime

from fastapi.testclient import TestClient
from sqlalchemy import text

from agenith.identity.infrastructure.repository import EmailVerificationTokenRepository


def _register_and_get_token(client: TestClient, sent_emails: list[dict], email: str) -> str:
    client.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    body = sent_emails[-1]["body"]
    return body.rsplit(": ", 1)[-1].strip()


def test_verify_email_success_then_unverified_login_fails_before(
    client: TestClient, sent_emails: list[dict]
) -> None:
    token = _register_and_get_token(client, sent_emails, "verify1@example.com")

    pre_verify_login = client.post(
        "/auth/login", json={"email": "verify1@example.com", "password": "Str0ng!Pass"}
    )
    assert pre_verify_login.status_code == 403
    assert pre_verify_login.json()["detail"]["error"]["code"] == "email_not_verified"

    response = client.post("/auth/verify-email", json={"token": token})
    assert response.status_code == 200
    assert response.json() == {"status": "verified"}

    post_verify_login = client.post(
        "/auth/login", json={"email": "verify1@example.com", "password": "Str0ng!Pass"}
    )
    assert post_verify_login.status_code == 200


def test_verify_email_rejects_reused_token(client: TestClient, sent_emails: list[dict]) -> None:
    token = _register_and_get_token(client, sent_emails, "verify2@example.com")

    first = client.post("/auth/verify-email", json={"token": token})
    assert first.status_code == 200

    second = client.post("/auth/verify-email", json={"token": token})
    assert second.status_code == 400
    assert second.json()["detail"]["error"]["code"] == "token_invalid"


def test_verify_email_rejects_unknown_token(client: TestClient) -> None:
    response = client.post("/auth/verify-email", json={"token": "not-a-real-token"})
    assert response.status_code == 400
    assert response.json()["detail"]["error"]["code"] == "token_invalid"


def test_repository_invalidate_unused_tokens_for_user(
    client: TestClient, sent_emails: list[dict], db_session_factory
) -> None:
    """Covers the repository-level primitive behind the Edge Cases "only the newest
    token is valid" rule (EmailVerificationTokenRepository.invalidate_unused_for_user).

    No `/auth/*` contract endpoint currently triggers a second verification-token issuance
    for an already-registered address — register.py intentionally does not re-issue a token
    on duplicate registration (non-enumeration, FR-004). The repository primitive exists and
    is exercised here directly; wiring a dedicated resend-verification endpoint is out of
    contract scope for 002 (contracts/auth-api.md has no such endpoint) and would need a
    spec/contract addition, not a silent behavior change.
    """
    _register_and_get_token(client, sent_emails, "verify3@example.com")

    db = db_session_factory()
    try:
        repo = EmailVerificationTokenRepository(db)
        user_id = db.execute(
            text("SELECT id FROM users WHERE email = :email"),
            {"email": "verify3@example.com"},
        ).scalar_one()

        active_query = text(
            "SELECT used_at FROM email_verification_tokens WHERE user_id = :uid"
        )
        active_before = [
            row for row in db.execute(active_query, {"uid": user_id}).fetchall()
            if row.used_at is None
        ]
        assert len(active_before) == 1

        repo.invalidate_unused_for_user(user_id, datetime.now(UTC))
        db.commit()

        active_after = [
            row for row in db.execute(active_query, {"uid": user_id}).fetchall()
            if row.used_at is None
        ]
        assert len(active_after) == 0
    finally:
        db.close()
