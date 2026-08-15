"""Configure an autonomy policy for a risk class within a scope (feature 013, FR-002/FR-003, T019)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.domain import policy_matrix
from agenith.approvals.domain.entities import ApprovalPolicy, AutonomyLevel, RiskClass, ScopeType
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def set_policy(
    db: DbSession,
    actor_user_id: uuid.UUID,
    scope_type: ScopeType,
    scope_id: uuid.UUID,
    risk_class: RiskClass,
    autonomy_level: AutonomyLevel,
) -> ApprovalPolicy:
    """Validates FR-003's floor before writing (raises PolicyFloorViolation on violation)."""
    policy_matrix.validate_floor(risk_class, autonomy_level)

    repo = ApprovalRepository(db)
    policy = repo.upsert_policy(scope_type, scope_id, risk_class, autonomy_level, actor_user_id)

    audit_kwargs: dict = {}
    if scope_type == ScopeType.PROJECT:
        audit_kwargs["project_id"] = scope_id
    elif scope_type == ScopeType.WORKSPACE:
        audit_kwargs["workspace_id"] = scope_id
    else:
        audit_kwargs["organization_id"] = scope_id

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.APPROVAL_POLICY_SET,
        actor_user_id=actor_user_id,
        event_metadata={"risk_class": risk_class.value, "autonomy_level": autonomy_level.value},
        **audit_kwargs,
    )
    return policy
