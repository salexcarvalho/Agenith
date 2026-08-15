"""Explicitly deletes a memory record (feature 014, FR-012). Soft-delete (`deleted_at`), making
it immediately unretrievable through every retrieval path — same-Project and any active
cross-project grant (both funnel through the shared `_visible_memory_for_project` filter).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.record_audit_entry import record_audit_entry
from agenith.agents.domain.entities import MemoryRecord
from agenith.agents.domain.errors import MemoryRecordNotFound
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def delete_memory_record(db: DbSession, actor_user_id: uuid.UUID, project_id: uuid.UUID, record_id: uuid.UUID) -> MemoryRecord:
    repo = AgentRepository(db)
    record = repo.get_memory_record_by_id(record_id)
    if record is None or record.project_id != project_id:
        raise MemoryRecordNotFound()

    deleted = repo.delete_memory_record(record_id)
    record_audit_entry(
        db,
        AuthorizationAuditEventType.MEMORY_RECORD_DELETED,
        actor_user_id,
        project_id,
        event_metadata={"record_id": str(record_id)},
    )
    return deleted
