from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import AiModelCatalogEntry
from agenith.ai.domain.errors import CatalogEntryNotFound
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def disable_model(
    db: DbSession, actor_user_id: uuid.UUID, organization_id: uuid.UUID, entry_id: uuid.UUID
) -> AiModelCatalogEntry:
    repo = AiCatalogRepository(db)
    entry = repo.get_catalog_entry(entry_id)
    if entry is None or entry.organization_id != organization_id:
        raise CatalogEntryNotFound(entry_id)

    updated = repo.set_catalog_entry_enabled(entry_id, False)
    assert updated is not None

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.AI_MODEL_DISABLED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        event_metadata={"model_id": entry.model_id},
    )
    return updated
