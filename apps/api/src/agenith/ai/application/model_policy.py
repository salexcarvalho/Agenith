"""Feature 038 — workspace model policy (default/fallback/per-agent overrides).

Every referenced entry must be an *enabled* member of the workspace's effective catalog —
this is how the product invariant "users only pick admin-enabled models" is enforced at the
write boundary. Resolution (agents/application/resolve_model.py) re-checks eligibility at
read time and fails safe to the legacy first-enabled behavior.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.agents.domain import catalog as agent_catalog
from agenith.ai.infrastructure.models import AgentModelOverrideModel, WorkspaceModelPolicyModel
from agenith.ai.infrastructure.repository import AiCatalogRepository


class EntryNotEligible(Exception):
    """Referenced catalog entry is missing, disabled, or outside the effective catalog."""


class UnknownAgent(Exception):
    """Override references an agent id not present in the agent catalog."""


@dataclass
class ModelPolicy:
    default_entry_id: uuid.UUID | None
    fallback_entry_id: uuid.UUID | None
    agent_overrides: dict[str, uuid.UUID] = field(default_factory=dict)


def get_model_policy(db: DbSession, workspace_id: uuid.UUID) -> ModelPolicy:
    policy = db.execute(
        select(WorkspaceModelPolicyModel).where(
            WorkspaceModelPolicyModel.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
    overrides = {
        row.agent_id: row.entry_id
        for row in db.execute(
            select(AgentModelOverrideModel).where(
                AgentModelOverrideModel.workspace_id == workspace_id
            )
        ).scalars()
    }
    if policy is None:
        return ModelPolicy(default_entry_id=None, fallback_entry_id=None, agent_overrides=overrides)
    return ModelPolicy(
        default_entry_id=policy.default_entry_id,
        fallback_entry_id=policy.fallback_entry_id,
        agent_overrides=overrides,
    )


def _eligible_entry_ids(db: DbSession, workspace_id: uuid.UUID, organization_id: uuid.UUID) -> set[uuid.UUID]:
    entries = AiCatalogRepository(db).get_effective_catalog(workspace_id, organization_id)
    return {entry.id for entry in entries if entry.enabled}


def update_model_policy(
    db: DbSession,
    actor_user_id: uuid.UUID,
    workspace_id: uuid.UUID,
    organization_id: uuid.UUID,
    default_entry_id: uuid.UUID,
    fallback_entry_id: uuid.UUID | None,
    agent_overrides: dict[str, uuid.UUID],
) -> ModelPolicy:
    eligible = _eligible_entry_ids(db, workspace_id, organization_id)
    referenced = {default_entry_id, *agent_overrides.values()}
    if fallback_entry_id is not None:
        referenced.add(fallback_entry_id)
    if not referenced.issubset(eligible):
        raise EntryNotEligible()
    for agent_id in agent_overrides:
        if agent_catalog.get_agent(agent_id) is None:
            raise UnknownAgent(agent_id)

    policy = db.execute(
        select(WorkspaceModelPolicyModel).where(
            WorkspaceModelPolicyModel.workspace_id == workspace_id
        )
    ).scalar_one_or_none()
    if policy is None:
        policy = WorkspaceModelPolicyModel(
            workspace_id=workspace_id,
            default_entry_id=default_entry_id,
            fallback_entry_id=fallback_entry_id,
            updated_by=actor_user_id,
        )
        db.add(policy)
    else:
        policy.default_entry_id = default_entry_id
        policy.fallback_entry_id = fallback_entry_id
        policy.updated_by = actor_user_id

    db.query(AgentModelOverrideModel).filter_by(workspace_id=workspace_id).delete()
    for agent_id, entry_id in agent_overrides.items():
        db.add(
            AgentModelOverrideModel(workspace_id=workspace_id, agent_id=agent_id, entry_id=entry_id)
        )
    db.flush()
    return get_model_policy(db, workspace_id)
