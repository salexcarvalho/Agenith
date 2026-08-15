from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.domain.errors import InvalidPassword, TokenInvalid
from agenith.identity.domain.password_policy import validate_password
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import PasswordResetTokenModel
from agenith.identity.infrastructure.password_hasher import hash_password
from agenith.identity.infrastructure.repository import (
    PasswordResetTokenRepository,
    SessionRepository,
    UserRepository,
)
from agenith.identity.infrastructure.token_generator import generate_token, hash_token
from agenith.notifications.application.create_notification import create_notification

RESET_TOKEN_TTL = timedelta(hours=1)


class PasswordResetUseCase:
    def __init__(
        self,
        users: UserRepository,
        reset_tokens: PasswordResetTokenRepository,
        sessions: SessionRepository | None,
        db: DbSession | None,
        settings: Settings | None,
        audit: AuditWriter,
    ) -> None:
        self._users = users
        self._reset_tokens = reset_tokens
        self._sessions = sessions
        self._db = db
        self._settings = settings
        self._audit = audit

    def request_reset(self, email: str) -> None:
        # Non-enumerating (FR-010/SC-006): identical behavior/response regardless of match.
        user = self._users.get_by_email(email)
        if user is None:
            return

        now = datetime.now(UTC)
        raw_token, token_hash = generate_token()
        reset_token = PasswordResetTokenModel(
            id=uuid.uuid4(),
            user_id=user.id,
            token_hash=token_hash,
            expires_at=now + RESET_TOKEN_TTL,
            used_at=None,
            created_at=now,
        )
        self._reset_tokens.create(reset_token)

        if self._db is not None and self._settings is not None:
            create_notification(
                self._db,
                self._settings,
                recipient_user_id=user.id,
                event_type="password_reset_requested",
                content_snapshot={"email": user.email},
                dedup_key=str(reset_token.id),
                template_context={"token": raw_token},
            )

        self._audit.record("password_reset_requested", user.id)

    def confirm_reset(self, raw_token: str, new_password: str) -> None:
        violations = validate_password(new_password)
        if violations:
            raise InvalidPassword(violations)

        now = datetime.now(UTC)
        token = self._reset_tokens.get_by_hash(hash_token(raw_token))
        if token is None or token.used_at is not None or token.expires_at <= now:
            raise TokenInvalid()

        user = self._users.get_by_id(token.user_id)
        if user is None:
            raise TokenInvalid()

        user.password_hash = hash_password(new_password)
        self._users.save(user)

        token.used_at = now
        self._reset_tokens.save(token)

        if self._sessions is not None:
            self._sessions.revoke_all_for_user(user.id, now)

        self._audit.record("password_reset_completed", user.id)
