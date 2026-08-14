import uuid
from datetime import UTC, datetime, timedelta

from agenith.identity.domain.entities import EmailVerificationToken, PasswordResetToken, Session


def _now() -> datetime:
    return datetime.now(UTC)


def test_email_verification_token_valid_when_unused_and_unexpired() -> None:
    token = EmailVerificationToken(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        token_hash="hash",
        expires_at=_now() + timedelta(hours=1),
        used_at=None,
        created_at=_now(),
    )
    assert token.is_valid(_now()) is True


def test_email_verification_token_invalid_when_used() -> None:
    token = EmailVerificationToken(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        token_hash="hash",
        expires_at=_now() + timedelta(hours=1),
        used_at=_now(),
        created_at=_now(),
    )
    assert token.is_valid(_now()) is False


def test_email_verification_token_invalid_when_expired() -> None:
    token = EmailVerificationToken(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        token_hash="hash",
        expires_at=_now() - timedelta(seconds=1),
        used_at=None,
        created_at=_now(),
    )
    assert token.is_valid(_now()) is False


def test_password_reset_token_lifecycle_mirrors_verification_token() -> None:
    token = PasswordResetToken(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        token_hash="hash",
        expires_at=_now() + timedelta(hours=1),
        used_at=None,
        created_at=_now(),
    )
    assert token.is_valid(_now()) is True


def test_session_active_within_idle_timeout() -> None:
    session = Session(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        created_at=_now() - timedelta(hours=2),
        last_used_at=_now() - timedelta(hours=1),
        revoked_at=None,
        client_descriptor=None,
    )
    assert session.is_active(_now(), idle_timeout_seconds=24 * 60 * 60) is True


def test_session_inactive_past_idle_timeout() -> None:
    session = Session(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        created_at=_now() - timedelta(hours=30),
        last_used_at=_now() - timedelta(hours=25),
        revoked_at=None,
        client_descriptor=None,
    )
    assert session.is_active(_now(), idle_timeout_seconds=24 * 60 * 60) is False


def test_session_inactive_when_revoked_even_if_recently_used() -> None:
    session = Session(
        id=uuid.uuid4(),
        user_id=uuid.uuid4(),
        created_at=_now() - timedelta(minutes=10),
        last_used_at=_now(),
        revoked_at=_now(),
        client_descriptor=None,
    )
    assert session.is_active(_now(), idle_timeout_seconds=24 * 60 * 60) is False
