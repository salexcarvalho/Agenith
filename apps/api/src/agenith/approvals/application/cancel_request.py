"""Cancels a request when its originating action is cancelled/abandoned (feature 013, FR-012, T041)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.domain.entities import ApprovalRequest, RequestStatus
from agenith.approvals.domain.errors import NotRequestInitiator, RequestNotPending
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def cancel_request(db: DbSession, actor_user_id: uuid.UUID, request_id: uuid.UUID) -> ApprovalRequest:
    repo = ApprovalRepository(db)
    request = repo.get_request_by_id(request_id)
    assert request is not None

    if actor_user_id != request.initiating_actor_id:
        raise NotRequestInitiator(str(request_id))

    if request.status != RequestStatus.PENDING:
        raise RequestNotPending(str(request_id))

    updated = repo.update_request_status(request_id, RequestStatus.CANCELLED)
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.APPROVAL_REQUEST_CANCELLED,
        actor_user_id=actor_user_id,
        project_id=request.project_id,
        event_metadata={"request_id": str(request_id)},
    )
    return updated
