"""Scoped usage/cost dashboard aggregation (feature 011, FR-012/FR-013).

`cost_is_estimate` is always `true`, present on every response — a structural reinforcement
of FR-010's labeling requirement, not just UI copy (contracts/ai-gateway-usage-api.md).
"""
from __future__ import annotations

import uuid
from collections import defaultdict

from sqlalchemy.orm import Session as DbSession

from agenith.ai.infrastructure.repository import AiCatalogRepository


def get_usage_dashboard(
    db: DbSession,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
) -> dict:
    repo = AiCatalogRepository(db)
    records = repo.list_usage_records(
        organization_id=organization_id, workspace_id=workspace_id, project_id=project_id
    )

    by_provider: dict[str, float] = defaultdict(float)
    by_model: dict[str, float] = defaultdict(float)
    by_user: dict[str, float] = defaultdict(float)
    total_cost = 0.0

    for r in records:
        cost = r.estimated_cost or 0.0
        by_provider[r.provider] += cost
        by_model[r.model_id] += cost
        by_user[str(r.user_id)] += cost
        total_cost += cost

    return {
        "total_by_provider": [{"provider": p, "estimated_cost": c} for p, c in by_provider.items()],
        "total_by_model": [{"model_id": m, "estimated_cost": c} for m, c in by_model.items()],
        "total_by_user": [{"user_id": u, "estimated_cost": c} for u, c in by_user.items()],
        "total_estimated_cost": total_cost,
        "cost_is_estimate": True,
        "record_count": len(records),
    }
