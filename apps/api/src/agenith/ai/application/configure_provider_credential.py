"""Configure (first time) or rotate (subsequent) a provider credential (FR-002/FR-004).

Rotation does NOT cascade-disable dependent catalog entries (FR-010 exemption) — a rotated
credential is presumed to still validly represent that provider until proven otherwise at
011's invocation time.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import AiProviderCredential
from agenith.ai.domain.errors import InvalidKeyFormat
from agenith.ai.domain.provider_registry import is_supported_provider, validate_key_format
from agenith.ai.infrastructure.encryption import CredentialCipher, mask
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def configure_provider_credential(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    provider: str,
    api_key: str,
) -> tuple[AiProviderCredential, bool]:
    """Returns (credential, is_new) — is_new distinguishes 201 (configure) from 200 (rotate)."""
    if not is_supported_provider(provider) or not validate_key_format(provider, api_key):
        raise InvalidKeyFormat(provider)

    repo = AiCatalogRepository(db)
    is_new = repo.get_credential_by_provider(organization_id, provider) is None

    cipher = CredentialCipher(encryption_key)
    encrypted_value = cipher.encrypt(api_key)
    masked_display = mask(api_key)

    credential = repo.upsert_credential(
        organization_id=organization_id,
        provider=provider,
        encrypted_value=encrypted_value,
        masked_display=masked_display,
        configured_by=actor_user_id,
    )

    record_audit_event(
        db=db,
        event_type=(
            AuthorizationAuditEventType.AI_CREDENTIAL_CONFIGURED
            if is_new
            else AuthorizationAuditEventType.AI_CREDENTIAL_ROTATED
        ),
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        event_metadata={"provider": provider},
    )

    return credential, is_new
