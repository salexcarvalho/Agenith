"""Wraps AiCatalogRepository.create_usage_record (feature 011, FR-006/FR-007).

Called from application/invoke_gateway.py at the precise points FR-006/FR-007 specify:
exactly once per invocation that reaches a provider (success or failure), never for a
pre-dispatch (catalog-ineligible) rejection.
"""
from __future__ import annotations

import uuid

from agenith.ai.domain.entities import AiUsageRecord
from agenith.ai.infrastructure.repository import AiCatalogRepository


def record_usage(
    repo: AiCatalogRepository,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID | None,
    user_id: uuid.UUID,
    provider: str,
    model_id: str,
    input_tokens: int | None,
    output_tokens: int | None,
    latency_ms: int,
    status: str,
    error_code: str | None,
    estimated_cost: float | None,
) -> AiUsageRecord:
    return repo.create_usage_record(
        organization_id=organization_id,
        workspace_id=workspace_id,
        project_id=project_id,
        user_id=user_id,
        provider=provider,
        model_id=model_id,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        latency_ms=latency_ms,
        status=status,
        error_code=error_code,
        estimated_cost=estimated_cost,
    )
