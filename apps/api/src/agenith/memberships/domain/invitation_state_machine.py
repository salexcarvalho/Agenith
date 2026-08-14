"""Invitation state machine (feature 004).

Pure state-machine validation for ProjectInvitation transitions.
Framework-free: no SQLAlchemy imports.
"""
from agenith.memberships.domain.entities import InvitationState
from agenith.memberships.domain.errors import (
    InvitationExpired,
    InvitationNotApproved,
    InvitationNotPending,
)


def validate_transition(
    current_state: InvitationState,
    target_state: InvitationState,
) -> None:
    """Validate a state transition.

    Valid transitions:
    - pending -> approved, rejected, canceled, expired
    - approved -> accepted, canceled, expired
    - rejected, accepted, expired, canceled -> (terminal, no transitions)

    Args:
        current_state: Current invitation state
        target_state: Desired target state

    Raises:
        InvitationNotPending: If trying to approve/reject but not pending
        InvitationNotApproved: If trying to accept but not approved
        InvitationExpired: If trying to accept when expired
    """
    if current_state == target_state:
        # No-op, allow
        return

    # Terminal states: no outgoing transitions
    if current_state in (InvitationState.REJECTED, InvitationState.ACCEPTED, InvitationState.CANCELED):
        raise InvitationNotPending(f"Cannot transition from terminal state {current_state}")

    # Pending state transitions
    if current_state == InvitationState.PENDING:
        if target_state in (InvitationState.APPROVED, InvitationState.REJECTED, InvitationState.CANCELED, InvitationState.EXPIRED):
            return  # Valid
        else:
            raise InvitationNotPending(f"Cannot transition from PENDING to {target_state}")

    # Approved state transitions
    if current_state == InvitationState.APPROVED:
        if target_state in (InvitationState.ACCEPTED, InvitationState.CANCELED, InvitationState.EXPIRED):
            return  # Valid
        else:
            raise InvitationNotApproved(f"Cannot transition from APPROVED to {target_state}")

    # Expired is terminal
    if current_state == InvitationState.EXPIRED:
        raise InvitationExpired("Cannot transition from EXPIRED state")

    raise ValueError(f"Unexpected state transition: {current_state} -> {target_state}")
