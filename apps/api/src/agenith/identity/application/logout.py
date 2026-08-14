from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.repository import SessionRepository


class LogoutUseCase:
    def __init__(self, sessions: SessionRepository, audit: AuditWriter) -> None:
        self._sessions = sessions
        self._audit = audit

    def execute_single(self, session_id: uuid.UUID, user_id: uuid.UUID) -> None:
        session = self._sessions.get_by_id(session_id)
        if session is None:
            return
        session.revoked_at = datetime.now(UTC)
        self._sessions.save(session)
        self._audit.record("logout", user_id)

    def execute_all(self, user_id: uuid.UUID) -> None:
        now = datetime.now(UTC)
        self._sessions.revoke_all_for_user(user_id, now)
        self._audit.record("logout_all", user_id)
