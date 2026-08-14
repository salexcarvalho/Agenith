from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.identity.domain.errors import SessionNotFound
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import SessionModel
from agenith.identity.infrastructure.repository import SessionRepository


class SessionsUseCase:
    def __init__(self, sessions: SessionRepository, audit: AuditWriter | None = None) -> None:
        self._sessions = sessions
        self._audit = audit

    def list_for_user(
        self, user_id: uuid.UUID, current_session_id: uuid.UUID
    ) -> list[SessionModel]:
        return self._sessions.list_active_for_user(user_id)

    def revoke(self, session_id: str, requesting_user_id: uuid.UUID) -> None:
        try:
            target_id = uuid.UUID(session_id)
        except ValueError:
            raise SessionNotFound() from None

        session = self._sessions.get_by_id(target_id)
        if session is None or session.user_id != requesting_user_id:
            # Same error for "not found" and "belongs to someone else" — no ownership
            # signal leaked to the caller (mirrors the non-enumeration discipline elsewhere).
            raise SessionNotFound()

        session.revoked_at = datetime.now(UTC)
        self._sessions.save(session)

        if self._audit is not None:
            self._audit.record(
                "session_revoked", requesting_user_id, {"session_id": str(target_id)}
            )
