"""Merges stored policy rows with FR-004's defaults for a scope (feature 013, T020)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.domain.entities import AutonomyLevel, RiskClass, ScopeType
from agenith.approvals.domain.policy_matrix import default_for
from agenith.approvals.infrastructure.repository import ApprovalRepository


@dataclass
class PolicyView:
    risk_class: RiskClass
    autonomy_level: AutonomyLevel
    is_default: bool


def get_policy(db: DbSession, scope_type: ScopeType, scope_id: uuid.UUID) -> list[PolicyView]:
    """Returns all 6 risk classes for a scope, each either its configured row or FR-004's default."""
    repo = ApprovalRepository(db)
    configured = {p.risk_class: p for p in repo.list_policies_for_scope(scope_type, scope_id)}

    views = []
    for risk_class in RiskClass:
        if risk_class in configured:
            views.append(
                PolicyView(risk_class=risk_class, autonomy_level=configured[risk_class].autonomy_level, is_default=False)
            )
        else:
            views.append(PolicyView(risk_class=risk_class, autonomy_level=default_for(risk_class), is_default=True))
    return views


def resolve_effective_autonomy(
    db: DbSession, project_id: uuid.UUID, risk_class: RiskClass, workspace_id: uuid.UUID, organization_id: uuid.UUID
) -> AutonomyLevel:
    """Resolves the applicable autonomy level for a Project's action: most-specific scope wins
    (Project > Workspace > Organization > FR-004's hard-coded default).
    """
    repo = ApprovalRepository(db)
    for scope_type, scope_id in (
        (ScopeType.PROJECT, project_id),
        (ScopeType.WORKSPACE, workspace_id),
        (ScopeType.ORGANIZATION, organization_id),
    ):
        policy = repo.get_policy(scope_type, scope_id, risk_class)
        if policy is not None:
            return policy.autonomy_level
    return default_for(risk_class)
