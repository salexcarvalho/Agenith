"""Propose project invitation (feature 004, US2, T032)."""
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import (
    AuthorizationAuditEventType,
    ProjectRole,
)
from agenith.memberships.domain.errors import AlreadyMember, InvitationAlreadyPending
from agenith.memberships.infrastructure.repository import MembershipRepository

INVITATION_EXPIRY_DAYS = 7


def propose_invitation(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    invitee_user_id: uuid.UUID,
    suggested_role: ProjectRole,
) -> uuid.UUID:
    """Propose inviting a user to a project.

    Args:
        db: Database session
        actor_user_id: User proposing (must have invite capability)
        project_id: Project to invite to
        invitee_user_id: User being invited
        suggested_role: Role to grant if accepted

    Returns:
        Invitation ID

    Raises:
        AlreadyMember: If user is already a project member
        InvitationAlreadyPending: If pending invitation already exists
    """
    membership_repo = MembershipRepository(db)

    # Check not already a member
    if membership_repo.has_project_membership(invitee_user_id, project_id):
        raise AlreadyMember("User is already a member of this project")

    # Check no pending invitation exists
    existing = membership_repo.get_pending_invitation(project_id, invitee_user_id)
    if existing:
        raise InvitationAlreadyPending(
            "A pending invitation already exists for this user/project pair"
        )

    # Create invitation
    invitation_id = uuid.uuid4()
    expires_at = datetime.now(UTC) + timedelta(days=INVITATION_EXPIRY_DAYS)

    membership_repo.create_project_invitation(
        id=invitation_id,
        project_id=project_id,
        invitee_user_id=invitee_user_id,
        inviter_user_id=actor_user_id,
        suggested_role=suggested_role,
        expires_at=expires_at,
    )

    # Record audit event
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.INVITATION_PROPOSED,
        actor_user_id=actor_user_id,
        subject_user_id=invitee_user_id,
        project_id=project_id,
        event_metadata={
            "invitation_id": str(invitation_id),
            "suggested_role": suggested_role.value,
        },
    )

    return invitation_id
