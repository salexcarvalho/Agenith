"""Helper to record authorization audit events (feature 004, T016).

Called by every role-assignment and invitation-lifecycle use case to write
an AuthorizationAuditEvent row (FR-017).
"""
import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.memberships.infrastructure.repository import MembershipRepository


def record_audit_event(
    db: DbSession,
    event_type: AuthorizationAuditEventType,
    actor_user_id: uuid.UUID,
    subject_user_id: uuid.UUID | None = None,
    organization_id: uuid.UUID | None = None,
    workspace_id: uuid.UUID | None = None,
    project_id: uuid.UUID | None = None,
    event_metadata: dict | None = None,
) -> None:
    """Record an authorization audit event.

    The full tenancy path is always stored. Callers may pass only the narrowest scope they
    have on hand — a Project, say — and the enclosing Workspace and Organization are resolved
    here. That is not a convenience: the audit listing is filtered by `organization_id`, so a
    row written with only `project_id` is recorded and then permanently unreadable. The whole
    invitation lifecycle (propose/approve/reject/cancel/revoke) wrote exactly such rows, which
    left FR-017's trail invisible through the only endpoint that reads it.

    Args:
        db: Database session
        event_type: Type of authorization event
        actor_user_id: User who performed the action
        subject_user_id: User/entity affected by the action (optional)
        organization_id: Organization scope — derived from the narrower scopes when omitted
        workspace_id: Workspace scope — derived from `project_id` when omitted
        project_id: Project scope (optional)
        event_metadata: Additional context (e.g., old/new role)
    """
    workspace_id, organization_id = _resolve_tenancy_path(
        db, project_id, workspace_id, organization_id
    )
    repo = MembershipRepository(db)
    repo.record_audit_event(
        id=uuid.uuid4(),
        event_type=event_type,
        actor_user_id=actor_user_id,
        subject_user_id=subject_user_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        project_id=project_id,
        event_metadata=event_metadata,
    )


def _resolve_tenancy_path(
    db: DbSession,
    project_id: uuid.UUID | None,
    workspace_id: uuid.UUID | None,
    organization_id: uuid.UUID | None,
) -> tuple[uuid.UUID | None, uuid.UUID | None]:
    """Fill in the enclosing Workspace/Organization for a narrower scope."""
    from agenith.projects.infrastructure.repository import ProjectRepository
    from agenith.workspaces.infrastructure.repository import WorkspaceRepository

    if workspace_id is None and project_id is not None:
        project = ProjectRepository(db).get_by_id(project_id)
        if project is not None:
            workspace_id = project.workspace_id

    if organization_id is None and workspace_id is not None:
        workspace = WorkspaceRepository(db).get_by_id(workspace_id)
        if workspace is not None:
            organization_id = workspace.organization_id

    return workspace_id, organization_id
