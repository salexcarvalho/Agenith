"""Enable/disable a catalog entry (FR-008: reject enabling against a since-removed credential)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import AiModelCatalogEntry
from agenith.ai.domain.errors import CatalogEntryNotFound, NoCredentialForProvider
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def enable_model(
    db: DbSession, actor_user_id: uuid.UUID, organization_id: uuid.UUID, entry_id: uuid.UUID
) -> AiModelCatalogEntry:
    repo = AiCatalogRepository(db)
    entry = repo.get_catalog_entry(entry_id)
    if entry is None or entry.organization_id != organization_id:
        raise CatalogEntryNotFound(entry_id)

    credential = repo.get_credential_by_id(entry.provider_credential_id)
    if credential is None:
        raise NoCredentialForProvider(entry.provider_credential_id)

    updated = repo.set_catalog_entry_enabled(entry_id, True)
    assert updated is not None

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.AI_MODEL_ENABLED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        event_metadata={"model_id": entry.model_id},
    )
    return updated
