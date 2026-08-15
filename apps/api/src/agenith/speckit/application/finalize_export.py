"""Finalizes an export once its gating 013 ApprovalRequest resolves to approved (feature 015,
FR-009/FR-010/FR-011).

013's decide_request has no callback/webhook mechanism (013's own decoupled design, and this
codebase has no background-job infrastructure — 008's research.md already established that). This
module checks the request's current status on read (a poll pattern, explicitly an accepted
plan-level detail per tasks.md T027) — called from every route that could plausibly observe a
just-resolved request (context detail, export list/detail), so an approver deciding a request and
then any subsequent read of the context/export surfaces the finalized artifact without a separate
trigger.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.domain.entities import RequestStatus
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.speckit.domain.entities import SpecKitExport
from agenith.speckit.infrastructure.repository import SpecKitRepository


def finalize_export_if_approved(db: DbSession, context_id: uuid.UUID) -> SpecKitExport | None:
    repo = SpecKitRepository(db)
    context = repo.get_context_by_id(context_id)
    if context is None or not context.submitted_for_export or context.approval_request_id is None:
        return None

    existing = repo.get_export_by_context_id(context_id)
    if existing is not None:
        return existing

    approval_repo = ApprovalRepository(db)
    request = approval_repo.get_request_by_id(context.approval_request_id)
    if request is None:
        return None

    if request.status == RequestStatus.REJECTED:
        # FR-010: rejection produces no export, and the context becomes revisable/resubmittable
        # again — never left permanently stuck in the submitted state.
        repo.reset_submission(context_id)
        return None

    if request.status != RequestStatus.APPROVED:
        return None

    version_label = f"v{len(repo.list_exports_for_project(context.project_id)) + 1}"
    export = repo.create_export(
        project_id=context.project_id,
        context_id=context.id,
        approval_request_id=request.id,
        export_content=context.content_snapshot,
        version_label=version_label,
    )
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.SPECKIT_EXPORT_FINALIZED,
        actor_user_id=request.initiating_actor_id,
        project_id=context.project_id,
        event_metadata={"context_id": str(context_id), "export_id": str(export.id)},
    )
    return export
