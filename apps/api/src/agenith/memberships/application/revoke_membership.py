"""Revoke project membership (feature 004, US5, T055)."""
import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.memberships.domain.errors import NotFound
from agenith.memberships.infrastructure.repository import MembershipRepository


def revoke_membership(
    db: DbSession,
    actor_user_id: uuid.UUID,
    target_user_id: uuid.UUID,
    project_id: uuid.UUID,
) -> None:
    """Revoke a Project member's access by deleting their ProjectMembership.

    Args:
        db: Database session
        actor_user_id: User revoking (must be PROJECT_MANAGER of the Project)
        target_user_id: User whose Project access is being revoked
        project_id: Project ID

    Raises:
        NotFound: If target user has no existing ProjectMembership.
    """
    membership_repo = MembershipRepository(db)

    deleted = membership_repo.delete_project_membership(
        user_id=target_user_id, project_id=project_id,
    )
    if not deleted:
        raise NotFound("Target user is not a member of this project")

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.MEMBERSHIP_REVOKED,
        actor_user_id=actor_user_id,
        subject_user_id=target_user_id,
        project_id=project_id,
        event_metadata={"level": "project"},
    )
