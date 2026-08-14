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

    Args:
        db: Database session
        event_type: Type of authorization event
        actor_user_id: User who performed the action
        subject_user_id: User/entity affected by the action (optional)
        organization_id: Organization scope (optional)
        workspace_id: Workspace scope (optional)
        project_id: Project scope (optional)
        event_metadata: Additional context (e.g., old/new role)
    """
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
