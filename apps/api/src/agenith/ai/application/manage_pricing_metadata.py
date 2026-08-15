"""Pricing metadata CRUD, Organization-OWNER-only (010's precedent, feature 011)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import AiPricingMetadata
from agenith.ai.infrastructure.repository import AiCatalogRepository


def set_pricing_metadata(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    provider: str,
    model_id: str,
    input_token_rate: float,
    output_token_rate: float,
) -> AiPricingMetadata:
    repo = AiCatalogRepository(db)
    return repo.upsert_pricing(
        organization_id=organization_id,
        provider=provider,
        model_id=model_id,
        input_token_rate=input_token_rate,
        output_token_rate=output_token_rate,
        set_by=actor_user_id,
    )


def list_pricing_metadata(db: DbSession, organization_id: uuid.UUID) -> list[AiPricingMetadata]:
    repo = AiCatalogRepository(db)
    return repo.list_pricing(organization_id)
