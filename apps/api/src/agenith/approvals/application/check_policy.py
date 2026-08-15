"""The consultable policy-check function (feature 013, FR-005/FR-006, T027).

Decoupled from `agents` (012) per research.md Decision 2 — takes a risk class, scope identifiers,
and an opaque action-context payload; has no import dependency on 012's `agents` module.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.get_policy import resolve_effective_autonomy
from agenith.approvals.application.resolve_eligible_approvers import resolve_eligible_approvers
from agenith.approvals.domain.entities import AutonomyLevel, PolicyCheckOutcome, RiskClass
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.config import Settings
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.notifications.application.create_notification import create_notification


def check_policy(
    db: DbSession,
    risk_class: RiskClass,
    project_id: uuid.UUID,
    actor_id: uuid.UUID,
    action_context: dict,
    workspace_id: uuid.UUID,
    organization_id: uuid.UUID,
    settings: Settings | None = None,
) -> tuple[PolicyCheckOutcome, uuid.UUID | None]:
    """Resolves the applicable policy and returns (outcome, request_id | None)."""
    autonomy = resolve_effective_autonomy(db, project_id, risk_class, workspace_id, organization_id)

    if autonomy == AutonomyLevel.AUTO:
        return PolicyCheckOutcome.PROCEED, None

    if autonomy == AutonomyLevel.SUPERVISED:
        record_audit_event(
            db=db,
            event_type=AuthorizationAuditEventType.APPROVAL_SUPERVISED_ACTION_LOGGED,
            actor_user_id=actor_id,
            project_id=project_id,
            event_metadata={"risk_class": risk_class.value, "action_context": action_context},
        )
        return PolicyCheckOutcome.PROCEED_WITH_LOG, None

    if autonomy == AutonomyLevel.HUMAN_REQUIRED:
        repo = ApprovalRepository(db)
        request = repo.create_request(
            project_id=project_id, risk_class=risk_class, action_context=action_context, initiating_actor_id=actor_id
        )
        record_audit_event(
            db=db,
            event_type=AuthorizationAuditEventType.APPROVAL_REQUEST_CREATED,
            actor_user_id=actor_id,
            project_id=project_id,
            event_metadata={"risk_class": risk_class.value, "request_id": str(request.id)},
        )

        # Notify every eligible approver a decision is waiting on them (017 T021 — this file is
        # 013's own "decide_request.py-adjacent" request-creation point, data-model.md's
        # "approval_request_created" example event_type). `settings` is optional so 013's own
        # internal callers that predate 017 don't break; every real caller (013's router, 015,
        # 016) does pass it.
        if settings is not None:
            for approver_id in resolve_eligible_approvers(db, project_id, actor_id):
                create_notification(
                    db,
                    settings,
                    recipient_user_id=approver_id,
                    event_type="approval_request_created",
                    content_snapshot={"request_id": str(request.id), "risk_class": risk_class.value},
                    dedup_key=f"{request.id}:{approver_id}",
                    template_context={"risk_class": risk_class.value},
                )

        return PolicyCheckOutcome.BLOCKED_PENDING_APPROVAL, request.id

    # READ_ONLY: a hard ceiling, not an approval workflow — no ApprovalRequest created.
    return PolicyCheckOutcome.BLOCKED_UNCONDITIONALLY, None
