"""Requests final export, gated by 013's `check_policy()` (feature 015, FR-007/FR-008/FR-009,
research.md Decision 1). No separate gating logic — calls 013 exactly once per request.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.domain.entities import PolicyCheckOutcome, RiskClass
from agenith.config import Settings
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.speckit.domain.entities import SpecKitContext, SpecKitExport
from agenith.speckit.domain.errors import ContextAlreadySubmitted, ContextNotFound
from agenith.speckit.infrastructure.repository import SpecKitRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


def request_export(
    db: DbSession, actor_user_id: uuid.UUID, project_id: uuid.UUID, context_id: uuid.UUID, settings: Settings
) -> tuple[SpecKitContext, SpecKitExport | None]:
    """Returns (context, export). `export` is populated only when policy resolution produced an
    immediate finalize (AUTO/SUPERVISED) — otherwise it's None and the caller is pending approval.
    """
    repo = SpecKitRepository(db)
    context = repo.get_context_by_id(context_id)
    if context is None or context.project_id != project_id:
        raise ContextNotFound(str(context_id))

    if context.submitted_for_export:
        raise ContextAlreadySubmitted(str(context_id))

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    outcome, request_id = check_policy(
        db,
        RiskClass.INTERNAL_WRITE,
        project_id,
        actor_user_id,
        action_context={"context_id": str(context_id), "kind": "speckit_export"},
        workspace_id=workspace.id,
        organization_id=workspace.organization_id,
        settings=settings,
    )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.SPECKIT_EXPORT_REQUESTED,
        actor_user_id=actor_user_id,
        project_id=project_id,
        event_metadata={"context_id": str(context_id), "outcome": outcome.value},
    )

    if outcome in (PolicyCheckOutcome.PROCEED, PolicyCheckOutcome.PROCEED_WITH_LOG):
        # No ApprovalRequest was created (AUTO/SUPERVISED) — finalize immediately.
        # `approval_request_id` stays None: there is no approval decision to reference (FR-011
        # read practically as "traceable to what authorized it" — here, the policy resolution
        # itself, already captured in the audit event above). This path is only reachable for
        # INTERNAL_WRITE if an Organization/Workspace administrator has explicitly configured a
        # more permissive policy than 013's fail-closed HUMAN_REQUIRED default (013's floor only
        # restricts AUTO/SUPERVISED for DESTRUCTIVE/SECURITY_SENSITIVE, not INTERNAL_WRITE).
        context = repo.mark_submitted_for_export(context_id, approval_request_id=None)
        export = _finalize(repo, context)
        return context, export

    if outcome == PolicyCheckOutcome.BLOCKED_PENDING_APPROVAL:
        assert request_id is not None
        context = repo.mark_submitted_for_export(context_id, approval_request_id=request_id)
        return context, None

    # BLOCKED_UNCONDITIONALLY (READ_ONLY) — export permanently blocked; still mark submitted so
    # amendment is refused, matching the "only mutable during pre-export composition" invariant.
    context = repo.mark_submitted_for_export(context_id, approval_request_id=None)
    return context, None


def _finalize(repo: SpecKitRepository, context: SpecKitContext) -> SpecKitExport:
    version_label = f"v{len(repo.list_exports_for_project(context.project_id)) + 1}"
    return repo.create_export(
        project_id=context.project_id,
        context_id=context.id,
        approval_request_id=context.approval_request_id,
        export_content=context.content_snapshot,
        version_label=version_label,
    )
