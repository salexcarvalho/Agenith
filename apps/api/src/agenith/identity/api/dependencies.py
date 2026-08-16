from __future__ import annotations

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import redis as redis_lib
from fastapi import Cookie, Depends, Header, HTTPException, Request
from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings, get_settings
from agenith.db.session import build_engine, build_session_factory
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.rate_limiter import RateLimiter
from agenith.identity.infrastructure.repository import (
    AuthAuditEventRepository,
    EmailVerificationTokenRepository,
    PasswordResetTokenRepository,
    SessionRepository,
    UserPreferenceRepository,
    UserProfileRepository,
    UserRepository,
)
from agenith.notifications.port import NotificationPort
from agenith.notifications.smtp_adapter import SmtpNotificationAdapter

_settings = get_settings()
_engine = build_engine(_settings)
_session_factory = build_session_factory(_engine)
_redis_client = redis_lib.Redis.from_url(_settings.REDIS_URL, socket_connect_timeout=2)


def get_settings_dep() -> Settings:
    return _settings


def get_db() -> Iterator[DbSession]:
    db = _session_factory()
    try:
        yield db
        db.commit()
    except HTTPException:
        # An intentionally-raised HTTP error (401/403/422/429, ...) is a valid business
        # outcome, not a DB failure — writes made earlier in the same request (e.g. an
        # audit event recorded before a rate-limit rejection) must still be persisted.
        db.commit()
        raise
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def get_user_repository(db: DbSession = Depends(get_db)) -> UserRepository:
    return UserRepository(db)


def get_verification_token_repository(
    db: DbSession = Depends(get_db),
) -> EmailVerificationTokenRepository:
    return EmailVerificationTokenRepository(db)


def get_password_reset_token_repository(
    db: DbSession = Depends(get_db),
) -> PasswordResetTokenRepository:
    return PasswordResetTokenRepository(db)


def get_session_repository(db: DbSession = Depends(get_db)) -> SessionRepository:
    return SessionRepository(db)


def get_preference_repository(db: DbSession = Depends(get_db)) -> UserPreferenceRepository:
    return UserPreferenceRepository(db)


def get_profile_repository(db: DbSession = Depends(get_db)) -> UserProfileRepository:
    return UserProfileRepository(db)


def get_audit_writer(db: DbSession = Depends(get_db)) -> AuditWriter:
    return AuditWriter(AuthAuditEventRepository(db))


def get_notification_port(settings: Settings = Depends(get_settings_dep)) -> NotificationPort:
    return SmtpNotificationAdapter(settings)


def get_login_rate_limiter() -> RateLimiter:
    return RateLimiter(_redis_client, key_prefix="auth:login_attempts")


def get_registration_rate_limiter() -> RateLimiter:
    return RateLimiter(_redis_client, key_prefix="auth:registration_attempts")


def get_reset_request_rate_limiter() -> RateLimiter:
    return RateLimiter(_redis_client, key_prefix="auth:reset_request_attempts")


def get_change_password_rate_limiter() -> RateLimiter:
    return RateLimiter(_redis_client, key_prefix="auth:change_password_attempts")


def get_reactivation_rate_limiter() -> RateLimiter:
    return RateLimiter(_redis_client, key_prefix="auth:reactivation_attempts")


def client_descriptor_from_request(request: Request) -> str | None:
    return request.headers.get("user-agent")


def get_current_session(
    session_id: str | None = Cookie(default=None, alias="agenith_session"),
    sessions: SessionRepository = Depends(get_session_repository),
    settings: Settings = Depends(get_settings_dep),
):
    if session_id is None:
        raise HTTPException(status_code=401, detail={"error": {"code": "not_authenticated"}})

    try:
        session_uuid = uuid.UUID(session_id)
    except ValueError:
        raise HTTPException(status_code=401, detail={"error": {"code": "not_authenticated"}}) from None

    session = sessions.get_by_id(session_uuid)
    if session is None:
        raise HTTPException(status_code=401, detail={"error": {"code": "not_authenticated"}})

    now = datetime.now(UTC)
    if session.revoked_at is not None:
        raise HTTPException(status_code=401, detail={"error": {"code": "not_authenticated"}})

    idle_seconds = (now - session.last_used_at).total_seconds()
    if idle_seconds > settings.SESSION_IDLE_TIMEOUT_SECONDS:
        raise HTTPException(status_code=401, detail={"error": {"code": "not_authenticated"}})

    session.last_used_at = now
    sessions.save(session)

    return session


def verify_csrf(
    csrf_cookie: str | None = Cookie(default=None, alias="agenith_csrf"),
    csrf_header: str | None = Header(default=None, alias="X-CSRF-Token"),
) -> None:
    """Double-submit CSRF check (research.md) for cookie-authenticated mutations.

    A cross-site attacker can make the browser send the session cookie automatically,
    but cannot read agenith_csrf (it's a same-origin cookie) to set the matching header
    — so a mismatch or missing header means the request did not originate from a page
    that could read this cookie.
    """
    if not csrf_cookie or not csrf_header or csrf_cookie != csrf_header:
        raise HTTPException(status_code=403, detail={"error": {"code": "csrf_token_invalid"}})
