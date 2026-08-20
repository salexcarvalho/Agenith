"""Feature 036 — Google social login use cases (start + callback).

Linking rule (FR-003): identity (provider, subject) wins; otherwise match by email ONLY when
the email is verified on both sides. A new account is born verified and ACTIVE with an
unusable password (hash of a random secret that is never disclosed), so password login on it
fails as plain invalid_credentials — no enumeration.
"""
from __future__ import annotations

import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.domain.errors import AccountDeactivated, AccountNotVerified
from agenith.identity.domain.oidc import (
    STATE_TTL_SECONDS,
    OidcIdentity,
    OidcProviderPort,
    code_challenge_s256,
    generate_code_verifier,
    generate_state,
)
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import (
    LifecycleStateEnum,
    OidcStateModel,
    SessionModel,
    UserIdentityModel,
    UserModel,
)
from agenith.identity.infrastructure.password_hasher import hash_password

PROVIDER_GOOGLE = "google"


class SocialLoginUnavailable(Exception):
    """GOOGLE_OAUTH_* not configured."""


class InvalidOidcState(Exception):
    """Unknown, expired or already-consumed state."""


def _require_config(settings: Settings) -> None:
    if not (
        settings.GOOGLE_OAUTH_CLIENT_ID
        and settings.GOOGLE_OAUTH_CLIENT_SECRET
        and settings.GOOGLE_OAUTH_REDIRECT_URL
    ):
        raise SocialLoginUnavailable()


def start_google_login(db: DbSession, settings: Settings, provider: OidcProviderPort) -> str:
    _require_config(settings)
    state = generate_state()
    verifier = generate_code_verifier()
    db.add(OidcStateModel(state=state, code_verifier=verifier))
    db.flush()
    return provider.authorization_url(
        settings.GOOGLE_OAUTH_CLIENT_ID,
        settings.GOOGLE_OAUTH_REDIRECT_URL,
        state,
        code_challenge_s256(verifier),
    )


def _consume_state(db: DbSession, state: str) -> str:
    model = db.get(OidcStateModel, state)
    if model is None:
        raise InvalidOidcState()
    age = datetime.now(UTC) - model.created_at
    db.delete(model)
    db.flush()
    if age > timedelta(seconds=STATE_TTL_SECONDS):
        raise InvalidOidcState()
    return model.code_verifier


@dataclass
class SocialLoginResult:
    session_id: uuid.UUID
    outcome: str  # created | linked | returning


def complete_google_login(
    db: DbSession,
    settings: Settings,
    provider: OidcProviderPort,
    audit: AuditWriter,
    state: str,
    code: str,
    client_descriptor: str | None,
) -> SocialLoginResult:
    _require_config(settings)
    verifier = _consume_state(db, state)
    identity: OidcIdentity = provider.exchange_code(
        settings.GOOGLE_OAUTH_CLIENT_ID,
        settings.GOOGLE_OAUTH_CLIENT_SECRET,
        settings.GOOGLE_OAUTH_REDIRECT_URL,
        code,
        verifier,
    )

    if not identity.email_verified:
        audit.record("social_login_failure", None, {"reason": "provider_email_unverified"})
        raise AccountNotVerified()

    linked = db.execute(
        select(UserIdentityModel).where(
            UserIdentityModel.provider == PROVIDER_GOOGLE,
            UserIdentityModel.subject == identity.subject,
        )
    ).scalar_one_or_none()

    outcome = "returning"
    if linked is not None:
        user = db.get(UserModel, linked.user_id)
    else:
        user = db.execute(
            select(UserModel).where(UserModel.email == identity.email)
        ).scalar_one_or_none()
        if user is not None:
            # FR-003: linking by email demands the Agenith side verified too.
            if user.email_verified_at is None:
                audit.record("social_login_failure", user.id, {"reason": "local_email_unverified"})
                raise AccountNotVerified()
            outcome = "linked"
        else:
            now = datetime.now(UTC)
            user = UserModel(
                id=uuid.uuid4(),
                email=identity.email,
                password_hash=hash_password(secrets.token_urlsafe(32)),
                email_verified_at=now,
            )
            db.add(user)
            db.flush()
            outcome = "created"
        db.add(
            UserIdentityModel(
                user_id=user.id,
                provider=PROVIDER_GOOGLE,
                subject=identity.subject,
                provider_email=identity.email,
            )
        )
        db.flush()

    if user is None:  # identity row pointing at a deleted user — treat as unavailable account
        audit.record("social_login_failure", None, {"reason": "user_missing"})
        raise AccountDeactivated()
    if user.lifecycle_state != LifecycleStateEnum.ACTIVE:
        audit.record("social_login_failure", user.id, {"reason": "deactivated"})
        raise AccountDeactivated()

    now = datetime.now(UTC)
    session = SessionModel(
        id=uuid.uuid4(),
        user_id=user.id,
        created_at=now,
        last_used_at=now,
        revoked_at=None,
        client_descriptor=client_descriptor,
    )
    db.add(session)
    db.flush()
    audit.record("social_login_success", user.id, {"outcome": outcome})
    return SocialLoginResult(session_id=session.id, outcome=outcome)
