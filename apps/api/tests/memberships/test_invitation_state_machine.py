"""Tests for invitation_state_machine (feature 004, T018)."""
import pytest

from agenith.memberships.domain.entities import InvitationState
from agenith.memberships.domain.errors import (
    InvitationExpired,
    InvitationNotApproved,
    InvitationNotPending,
)
from agenith.memberships.domain.invitation_state_machine import validate_transition


class TestInvitationStateTransitions:
    """Test valid and invalid state transitions (T018)."""

    # Valid transitions from PENDING
    def test_pending_to_approved_valid(self):
        """pending -> approved is valid (no error)."""
        validate_transition(InvitationState.PENDING, InvitationState.APPROVED)

    def test_pending_to_rejected_valid(self):
        """pending -> rejected is valid (no error)."""
        validate_transition(InvitationState.PENDING, InvitationState.REJECTED)

    def test_pending_to_canceled_valid(self):
        """pending -> canceled is valid (no error)."""
        validate_transition(InvitationState.PENDING, InvitationState.CANCELED)

    def test_pending_to_expired_valid(self):
        """pending -> expired is valid (checked at action time)."""
        validate_transition(InvitationState.PENDING, InvitationState.EXPIRED)

    # Valid transitions from APPROVED
    def test_approved_to_accepted_valid(self):
        """approved -> accepted is valid (no error)."""
        validate_transition(InvitationState.APPROVED, InvitationState.ACCEPTED)

    def test_approved_to_canceled_valid(self):
        """approved -> canceled is valid (PM can cancel before acceptance)."""
        validate_transition(InvitationState.APPROVED, InvitationState.CANCELED)

    def test_approved_to_expired_valid(self):
        """approved -> expired is valid (expiry supersedes approval)."""
        validate_transition(InvitationState.APPROVED, InvitationState.EXPIRED)

    # Invalid transitions from PENDING
    def test_pending_to_accepted_invalid(self):
        """pending -> accepted is invalid (must be approved first)."""
        with pytest.raises(InvitationNotPending):
            validate_transition(InvitationState.PENDING, InvitationState.ACCEPTED)

    # Invalid transitions from APPROVED
    def test_approved_to_pending_invalid(self):
        """approved -> pending is invalid (backward transition)."""
        with pytest.raises(InvitationNotApproved):
            validate_transition(InvitationState.APPROVED, InvitationState.PENDING)

    def test_approved_to_rejected_invalid(self):
        """approved -> rejected is invalid (can't change decision after approval)."""
        with pytest.raises(InvitationNotApproved):
            validate_transition(InvitationState.APPROVED, InvitationState.REJECTED)

    # Terminal states: no outgoing transitions
    def test_rejected_terminal_no_transitions(self):
        """rejected state is terminal (no outgoing transitions)."""
        with pytest.raises(InvitationNotPending):
            validate_transition(InvitationState.REJECTED, InvitationState.APPROVED)

    def test_accepted_terminal_no_transitions(self):
        """accepted state is terminal (no outgoing transitions)."""
        with pytest.raises(InvitationNotPending):
            validate_transition(InvitationState.ACCEPTED, InvitationState.APPROVED)

    def test_canceled_terminal_no_transitions(self):
        """canceled state is terminal (no outgoing transitions)."""
        with pytest.raises(InvitationNotPending):
            validate_transition(InvitationState.CANCELED, InvitationState.APPROVED)

    def test_expired_terminal_no_transitions(self):
        """expired state is terminal (no outgoing transitions)."""
        with pytest.raises(InvitationExpired):
            validate_transition(InvitationState.EXPIRED, InvitationState.ACCEPTED)

    # No-op transitions
    def test_same_state_noop_allowed(self):
        """Transitioning to the same state is allowed (no-op)."""
        # Should not raise
        validate_transition(InvitationState.PENDING, InvitationState.PENDING)
        validate_transition(InvitationState.APPROVED, InvitationState.APPROVED)
        validate_transition(InvitationState.ACCEPTED, InvitationState.ACCEPTED)
