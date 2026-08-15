"""Approve project invitation (feature 004, US3, T038)."""
import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.infrastructure.repository import UserRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType, InvitationState
from agenith.memberships.domain.errors import (
    InvitationExpired,
    InvitationNotPending,
    NotFound,
)
from agenith.memberships.domain.invitation_state_machine import validate_transition
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.notifications.application.create_notification import create_notification


def approve_invitation(
    db: DbSession,
    actor_user_id: uuid.UUID,
    invitation_id: uuid.UUID,
    settings: Settings,
) -> datetime:
    """Approve a pending Project invitation.

    Args:
        db: Database session
        actor_user_id: User approving (must be PROJECT_MANAGER of the Project)
        invitation_id: Invitation to approve
        settings: Used to notify the invitee via 017's centralized notification entry point

    Returns:
        decided_at timestamp (as stored)

    Raises:
        NotFound: If the invitation does not exist.
        InvitationNotPending: If the invitation is not in `pending` state.
        InvitationExpired: If the invitation is past `expires_at`.
    """
    membership_repo = MembershipRepository(db)

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    if invitation is None:
        raise NotFound("Invitation not found")

    if invitation.state != InvitationState.PENDING:
        raise InvitationNotPending("Invitation is not pending")

    now = datetime.now(UTC)
    if invitation.expires_at <= now:
        raise InvitationExpired("Invitation has expired")

    validate_transition(invitation.state, InvitationState.APPROVED)

    updated = membership_repo.update_invitation_state(
        invitation_id=invitation_id,
        new_state=InvitationState.APPROVED,
        decided_by_user_id=actor_user_id,
        decided_at=now,
    )
    assert updated is not None
    assert updated.decided_at is not None

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.INVITATION_APPROVED,
        actor_user_id=actor_user_id,
        subject_user_id=invitation.invitee_user_id,
        project_id=invitation.project_id,
        event_metadata={"invitation_id": str(invitation_id)},
    )

    invitee = UserRepository(db).get_by_id(invitation.invitee_user_id)
    if invitee is not None:
        create_notification(
            db,
            settings,
            recipient_user_id=invitee.id,
            event_type="invitation_approved",
            content_snapshot={"invitation_id": str(invitation_id), "project_id": str(invitation.project_id)},
            dedup_key=str(invitation_id),
        )

    return updated.decided_at
