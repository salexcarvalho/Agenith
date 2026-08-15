from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.domain.errors import InvalidPassword
from agenith.identity.domain.password_policy import validate_password
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import EmailVerificationTokenModel, UserModel
from agenith.identity.infrastructure.password_hasher import hash_password
from agenith.identity.infrastructure.repository import (
    EmailVerificationTokenRepository,
    UserRepository,
)
from agenith.identity.infrastructure.token_generator import generate_token
from agenith.notifications.application.create_notification import create_notification

VERIFICATION_TOKEN_TTL = timedelta(hours=1)


@dataclass
class RegisterResult:
    status: str
    verification_required: bool


class RegisterUseCase:
    def __init__(
        self,
        users: UserRepository,
        verification_tokens: EmailVerificationTokenRepository,
        db: DbSession,
        settings: Settings,
        audit: AuditWriter,
    ) -> None:
        self._users = users
        self._verification_tokens = verification_tokens
        self._db = db
        self._settings = settings
        self._audit = audit

    def execute(self, email: str, password: str) -> RegisterResult:
        violations = validate_password(password)
        if violations:
            raise InvalidPassword(violations)

        existing = self._users.get_by_email(email)
        now = datetime.now(UTC)

        if existing is not None:
            # Non-enumerating: behave identically to the fresh-registration happy path
            # (FR-004/SC-006) — no account is created, no email sent, same response shape.
            return RegisterResult(status="registered", verification_required=True)

        user = UserModel(
            id=uuid.uuid4(),
            email=email,
            password_hash=hash_password(password),
            email_verified_at=None,
            created_at=now,
            updated_at=now,
        )
        self._users.create(user)

        raw_token, token_hash = generate_token()
        verification_token = EmailVerificationTokenModel(
            id=uuid.uuid4(),
            user_id=user.id,
            token_hash=token_hash,
            expires_at=now + VERIFICATION_TOKEN_TTL,
            used_at=None,
            created_at=now,
        )
        self._verification_tokens.create(verification_token)

        create_notification(
            self._db,
            self._settings,
            recipient_user_id=user.id,
            event_type="email_verification_requested",
            content_snapshot={"email": user.email},
            dedup_key=str(verification_token.id),
            template_context={"token": raw_token},
        )

        self._audit.record("registration", user.id)

        return RegisterResult(status="registered", verification_required=True)
