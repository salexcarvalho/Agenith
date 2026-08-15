"""Framework-free domain entities for AI provider credentials and model catalog (feature 010).

Constitution VII: no SQLAlchemy import here.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class AiProviderCredential:
    id: uuid.UUID
    organization_id: uuid.UUID
    provider: str
    encrypted_value: bytes
    masked_display: str
    configured_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    removed_at: datetime | None = None


@dataclass(frozen=True)
class AiModelCatalogEntry:
    id: uuid.UUID
    organization_id: uuid.UUID
    provider_credential_id: uuid.UUID
    model_id: str
    capabilities: dict
    enabled: bool
    registered_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class AiWorkspaceModelOverride:
    id: uuid.UUID
    workspace_id: uuid.UUID
    catalog_entry_id: uuid.UUID
    disabled_by: uuid.UUID
    created_at: datetime


@dataclass(frozen=True)
class WorkspaceOverridePermission:
    workspace_id: uuid.UUID
    override_permitted: bool
    granted_by: uuid.UUID | None
    granted_at: datetime | None


@dataclass(frozen=True)
class AiUsageRecord:
    """Immutable usage record (feature 011, FR-014). No update method exists for this entity."""

    id: uuid.UUID
    organization_id: uuid.UUID
    workspace_id: uuid.UUID
    project_id: uuid.UUID | None
    user_id: uuid.UUID
    provider: str
    model_id: str
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int
    status: str
    error_code: str | None
    estimated_cost: float | None
    agent_id: uuid.UUID | None
    skill_id: uuid.UUID | None
    run_id: uuid.UUID | None
    created_at: datetime


@dataclass(frozen=True)
class AiPricingMetadata:
    id: uuid.UUID
    organization_id: uuid.UUID
    provider: str
    model_id: str
    input_token_rate: float
    output_token_rate: float
    set_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
