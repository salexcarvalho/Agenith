"""Cost calculation, read at usage-record-creation time only (FR-011).

Pricing is never re-read or recalculated after the record is created — a later rate change
must not alter an already-created AiUsageRecord.estimated_cost.
"""
from __future__ import annotations

import uuid

from agenith.ai.infrastructure.repository import AiCatalogRepository


def calculate_cost(
    repo: AiCatalogRepository,
    organization_id: uuid.UUID,
    provider: str,
    model_id: str,
    input_tokens: int | None,
    output_tokens: int | None,
) -> tuple[float | None, bool]:
    """Returns (estimated_cost, estimated_cost_available).

    None/False when pricing is unconfigured OR token counts are unavailable (research.md
    Decision 4) — never 0, which would be a misleading "$0" (FR-009).
    """
    pricing = repo.get_pricing(organization_id, provider, model_id)
    if pricing is None or input_tokens is None or output_tokens is None:
        return None, False

    cost = (input_tokens * pricing.input_token_rate + output_tokens * pricing.output_token_rate) / 1000.0
    return cost, True
