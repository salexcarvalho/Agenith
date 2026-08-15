"""Resolves which model a run invokes on the agent's behalf (feature 012).

The start-run request has no explicit provider/model field (contracts/agents-runs-api.md) — a run
uses the first enabled entry in the Project's Workspace's effective catalog (010's
`get_effective_catalog`), consistent with research.md Decision 2's reuse of 011's gateway.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.infrastructure.repository import AiCatalogRepository


def resolve_default_model(
    db: DbSession, workspace_id: uuid.UUID, organization_id: uuid.UUID
) -> tuple[str, str] | None:
    """Returns (provider, model_id) for the first enabled effective-catalog entry, or None if the
    Workspace has no enabled model — callers must treat None as "no model configured", not an
    error (most Projects will not have AI configured at all)."""
    repo = AiCatalogRepository(db)
    entries = repo.get_effective_catalog(workspace_id, organization_id)
    if not entries:
        return None
    credentials_by_id = {c.id: c.provider for c in repo.list_credentials(organization_id)}
    entry = entries[0]
    provider = credentials_by_id.get(entry.provider_credential_id)
    if provider is None:
        return None
    return provider, entry.model_id
