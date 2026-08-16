"""Domain errors for RBAC and invitation lifecycle (feature 004)."""


class RBACDomainError(Exception):
    """Base error for RBAC domain violations."""



class LastOwnerRequired(RBACDomainError):
    """Attempt to remove or demote the last owner of an Organization."""



class CapabilityDenied(RBACDomainError):
    """User lacks a required capability for an action."""



class AlreadyMember(RBACDomainError):
    """Target user is already a member of the Project."""



class InvitationAlreadyPending(RBACDomainError):
    """A pending invitation already exists for the user/Project pair."""



class NotFound(RBACDomainError):
    """Requested resource not found."""



class InvitationNotPending(RBACDomainError):
    """Invitation is not in pending state."""



class InvitationNotApproved(RBACDomainError):
    """Invitation is not in approved state."""



class InvitationExpired(RBACDomainError):
    """Invitation has expired."""



class MembershipPathInvalid(RBACDomainError):
    """User's membership path (e.g., Organization membership) is no longer valid."""



class SelfTransferError(RBACDomainError):
    """Ownership transfer target cannot be the caller themselves (feature 025)."""


class NotOrganizationOwner(RBACDomainError):
    """Caller does not currently hold the OWNER role required for ownership transfer (feature 025)."""


class TransferTargetNotMember(RBACDomainError):
    """Ownership transfer target is not a member of the Organization (feature 025)."""

