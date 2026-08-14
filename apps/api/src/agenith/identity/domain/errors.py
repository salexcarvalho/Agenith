class IdentityError(Exception):
    """Base class for identity domain errors."""


class InvalidCredentials(IdentityError):
    """Login credentials did not match (email or password), never reveal which."""


class AccountNotVerified(IdentityError):
    """Account exists and credentials are correct, but email is not verified yet."""


class EmailAlreadyRegistered(IdentityError):
    """Registration email already has an account. Caller MUST NOT expose this to the client."""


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
