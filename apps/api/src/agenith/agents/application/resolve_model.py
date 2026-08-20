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


def _tuple_for_entry(repo: AiCatalogRepository, organization_id: uuid.UUID, entry) -> tuple[str, str] | None:
    credentials_by_id = {c.id: c.provider for c in repo.list_credentials(organization_id)}
    provider = credentials_by_id.get(entry.provider_credential_id)
    return (provider, entry.model_id) if provider else None


def resolve_model_for_agent(
    db: DbSession, workspace_id: uuid.UUID, organization_id: uuid.UUID, agent_id: str
) -> tuple[str, str] | None:
    """Feature 038 resolution order: agent override → policy default → first enabled entry.

    Fail-safe: a policy entry that is no longer enabled/effective is skipped silently and the
    next tier applies — an invalid policy must never crash or block a run (spec edge case)."""
    from agenith.ai.application.model_policy import get_model_policy

    repo = AiCatalogRepository(db)
    policy = get_model_policy(db, workspace_id)
    eligible_by_id = {
        entry.id: entry
        for entry in repo.get_effective_catalog(workspace_id, organization_id)
        if entry.enabled
    }
    for entry_id in (policy.agent_overrides.get(agent_id), policy.default_entry_id):
        if entry_id is not None and entry_id in eligible_by_id:
            resolved = _tuple_for_entry(repo, organization_id, eligible_by_id[entry_id])
            if resolved is not None:
                return resolved
    return resolve_default_model(db, workspace_id, organization_id)


def resolve_fallback_model(
    db: DbSession, workspace_id: uuid.UUID, organization_id: uuid.UUID
) -> tuple[str, str] | None:
    """The policy's fallback entry, if still eligible — used for the single retry (038 FR-004)."""
    from agenith.ai.application.model_policy import get_model_policy

    repo = AiCatalogRepository(db)
    policy = get_model_policy(db, workspace_id)
    if policy.fallback_entry_id is None:
        return None
    eligible_by_id = {
        entry.id: entry
        for entry in repo.get_effective_catalog(workspace_id, organization_id)
        if entry.enabled
    }
    entry = eligible_by_id.get(policy.fallback_entry_id)
    if entry is None:
        return None
    return _tuple_for_entry(repo, organization_id, entry)
