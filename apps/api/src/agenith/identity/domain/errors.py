from __future__ import annotations

from uuid import UUID


class IdentityError(Exception):
    """Base class for identity domain errors."""


class InvalidCredentials(IdentityError):
    """Login credentials did not match (email or password), never reveal which."""


class InvalidCurrentPassword(IdentityError):
    """In-session password change (feature 023): current password did not match — distinct
    from InvalidCredentials (login) so the client can show a specific, non-ambiguous error."""


class AccountNotVerified(IdentityError):
    """Account exists and credentials are correct, but email is not verified yet."""


class EmailAlreadyRegistered(IdentityError):
    """Registration email already has an account. Caller MUST NOT expose this to the client."""


class InvalidDisplayName(IdentityError):
    """Display name (feature 023) failed validation: empty after trim, or over 100 chars."""


class InvalidPassword(IdentityError):
    def __init__(self, violated_rules: list[str]) -> None:
        super().__init__("Password does not meet policy")
        self.violated_rules = violated_rules


class TokenInvalid(IdentityError):
    """Verification/reset token is missing, expired, or already used."""


class SessionNotFound(IdentityError):
    """Session does not exist or does not belong to the requesting user."""


class RateLimited(IdentityError):
    def __init__(self, retry_after_seconds: int) -> None:
        super().__init__("Rate limit exceeded")
        self.retry_after_seconds = retry_after_seconds


class AccountDeactivated(IdentityError):
    """Login attempted against an inactive or deleted account (feature 025)."""


class LastActiveOwnerError(IdentityError):
    """Action blocked: it would leave one or more Organizations with zero active OWNERs."""

    def __init__(self, organization_ids: list[UUID]) -> None:
        super().__init__("Action would leave an Organization without an active OWNER")
        self.organization_ids = organization_ids


class ConfirmationMismatch(IdentityError):
    """Deletion confirmation string did not match the required literal."""
