from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from agenith.identity.domain.errors import (
    AccountDeactivated,
    AccountNotVerified,
    InvalidCredentials,
)
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import LifecycleStateEnum, SessionModel
from agenith.identity.infrastructure.password_hasher import verify_password
from agenith.identity.infrastructure.repository import SessionRepository, UserRepository


@dataclass
class LoginResult:
    session_id: uuid.UUID


class LoginUseCase:
    def __init__(
        self,
        users: UserRepository,
        sessions: SessionRepository,
        audit: AuditWriter,
    ) -> None:
        self._users = users
        self._sessions = sessions
        self._audit = audit

    def execute(self, email: str, password: str, client_descriptor: str | None) -> LoginResult:
        user = self._users.get_by_email(email)

        if user is None or not verify_password(password, user.password_hash):
            self._audit.record("login_failure", user.id if user else None)
            raise InvalidCredentials()

        if user.lifecycle_state != LifecycleStateEnum.ACTIVE:
            self._audit.record("login_failure", user.id)
            raise AccountDeactivated()

        if user.email_verified_at is None:
            self._audit.record("login_failure", user.id)
            raise AccountNotVerified()

        now = datetime.now(UTC)
        session = SessionModel(
            id=uuid.uuid4(),
            user_id=user.id,
            created_at=now,
            last_used_at=now,
            revoked_at=None,
            client_descriptor=client_descriptor,
        )
        self._sessions.create(session)

        self._audit.record("login_success", user.id)

        return LoginResult(session_id=session.id)
