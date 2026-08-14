from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Literal

from agenith.identity.infrastructure.models import AuthAuditEventModel
from agenith.identity.infrastructure.repository import AuthAuditEventRepository

AuditEventType = Literal[
    "registration",
    "login_success",
    "login_failure",
    "logout",
    "logout_all",
    "password_reset_requested",
    "password_reset_completed",
    "session_revoked",
    "rate_limit_blocked",
]


class AuditWriter:
    def __init__(self, repository: AuthAuditEventRepository) -> None:
        self._repository = repository

    def record(
        self,
        event_type: AuditEventType,
        user_id: uuid.UUID | None,
        metadata: dict | None = None,
    ) -> AuthAuditEventModel:
        event = AuthAuditEventModel(
            id=uuid.uuid4(),
            user_id=user_id,
            event_type=event_type,
            occurred_at=datetime.now(UTC),
            event_metadata=metadata,
        )
        return self._repository.create(event)
