"""Remove a provider credential; cascades disable to dependent catalog entries (FR-010)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.errors import ProviderCredentialNotFound
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def remove_provider_credential(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    provider: str,
) -> None:
    repo = AiCatalogRepository(db)
    credential = repo.get_credential_by_provider(organization_id, provider)
    if credential is None:
        raise ProviderCredentialNotFound(provider)

    repo.disable_all_for_credential(credential.id)
    repo.delete_credential(credential.id)

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.AI_CREDENTIAL_REMOVED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        event_metadata={"provider": provider},
    )
