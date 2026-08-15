"""Register a model against a configured provider; defaults to disabled (FR-006/FR-007)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import AiModelCatalogEntry
from agenith.ai.domain.errors import NoCredentialForProvider
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def register_model(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    provider: str,
    model_id: str,
    capabilities: dict,
) -> AiModelCatalogEntry:
    repo = AiCatalogRepository(db)
    credential = repo.get_credential_by_provider(organization_id, provider)
    if credential is None:
        raise NoCredentialForProvider(provider)

    entry = repo.create_catalog_entry(
        organization_id=organization_id,
        provider_credential_id=credential.id,
        model_id=model_id,
        capabilities=capabilities,
        registered_by=actor_user_id,
    )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.AI_MODEL_REGISTERED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        event_metadata={"provider": provider, "model_id": model_id},
    )

    return entry
