"""Sets a Project's memory retention window (feature 014, FR-010)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.record_audit_entry import record_audit_entry
from agenith.agents.domain.entities import MemoryRetentionPolicy
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def set_retention_policy(
    db: DbSession, actor_user_id: uuid.UUID, project_id: uuid.UUID, window_days: int | None
) -> MemoryRetentionPolicy:
    repo = AgentRepository(db)
    policy = repo.set_retention_policy(project_id=project_id, window_days=window_days, set_by=actor_user_id)
    record_audit_entry(
        db,
        AuthorizationAuditEventType.MEMORY_RETENTION_POLICY_SET,
        actor_user_id,
        project_id,
        event_metadata={"window_days": window_days},
    )
    return policy
