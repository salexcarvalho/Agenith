"""Domain errors for the Approval Engine (feature 013)."""
from __future__ import annotations


class PolicyFloorViolation(Exception):
    """Attempted to configure AUTO/SUPERVISED for DESTRUCTIVE/SECURITY_SENSITIVE (FR-003)."""


class SelfApprovalRejected(Exception):
    """The deciding user is the same actor who initiated the request (FR-008)."""


class NotEligibleApprover(Exception):
    """The deciding user is not among the request's eligible approvers (FR-007)."""


class RequestNotPending(Exception):
    """A decision/cancellation was attempted against a non-pending request."""


class NotRequestInitiator(Exception):
    """Cancellation was attempted by someone other than the request's own initiator (feature 026)."""


class RationaleRequired(Exception):
    """A decision was submitted with an empty rationale (FR-010)."""
