"""Approve/reject a pending ApprovalRequest (feature 013, FR-007/FR-008/FR-010/FR-011, T035)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.resolve_eligible_approvers import resolve_eligible_approvers
from agenith.approvals.domain.entities import ApprovalDecision, DecisionType, RequestStatus
from agenith.approvals.domain.errors import (
    NotEligibleApprover,
    RationaleRequired,
    RequestNotPending,
    SelfApprovalRejected,
)
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def decide_request(
    db: DbSession,
    actor_user_id: uuid.UUID,
    request_id: uuid.UUID,
    decision: DecisionType,
    rationale: str,
) -> ApprovalDecision:
    repo = ApprovalRepository(db)
    request = repo.get_request_by_id(request_id)
    assert request is not None

    if request.status != RequestStatus.PENDING:
        raise RequestNotPending(str(request_id))

    if not rationale or not rationale.strip():
        raise RationaleRequired()

    # Self-approval is rejected unconditionally, checked first and independent of eligibility
    # resolution (Constitution III's human-in-the-loop independence guarantee, FR-008).
    if actor_user_id == request.initiating_actor_id:
        raise SelfApprovalRejected()

    eligible = resolve_eligible_approvers(db, request.project_id, request.initiating_actor_id)
    if actor_user_id not in eligible:
        raise NotEligibleApprover()

    decision_row = repo.add_decision(
        request_id=request_id, approver_id=actor_user_id, decision=decision, rationale=rationale
    )

    new_status = RequestStatus.APPROVED if decision == DecisionType.APPROVE else RequestStatus.REJECTED
    repo.update_request_status(request_id, new_status)

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.APPROVAL_DECISION_RECORDED,
        actor_user_id=actor_user_id,
        project_id=request.project_id,
        event_metadata={"request_id": str(request_id), "decision": decision.value, "rationale": rationale},
    )
    return decision_row
