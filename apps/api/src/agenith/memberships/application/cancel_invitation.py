"""Cancel project invitation (feature 004, US5, T054)."""
import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType, InvitationState
from agenith.memberships.domain.errors import InvitationNotPending, NotFound
from agenith.memberships.infrastructure.repository import MembershipRepository

_CANCELABLE_STATES = (InvitationState.PENDING, InvitationState.APPROVED)


def cancel_invitation(
    db: DbSession,
    actor_user_id: uuid.UUID,
    invitation_id: uuid.UUID,
) -> None:
    """Cancel a still-actionable (pending or approved, not yet accepted) invitation.

    Args:
        db: Database session
        actor_user_id: User canceling (must be the original inviter or a PROJECT_MANAGER)
        invitation_id: Invitation to cancel

    Raises:
        NotFound: If the invitation does not exist.
        InvitationNotPending: If the invitation is already in a terminal state
            (accepted/rejected/expired/already canceled).
    """
    membership_repo = MembershipRepository(db)

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    if invitation is None:
        raise NotFound("Invitation not found")

    if invitation.state not in _CANCELABLE_STATES:
        raise InvitationNotPending("Invitation is not in a cancelable state")

    membership_repo.update_invitation_state(
        invitation_id=invitation_id,
        new_state=InvitationState.CANCELED,
        canceled_by_user_id=actor_user_id,
    )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.INVITATION_CANCELED,
        actor_user_id=actor_user_id,
        subject_user_id=invitation.invitee_user_id,
        project_id=invitation.project_id,
        event_metadata={"invitation_id": str(invitation_id)},
    )
