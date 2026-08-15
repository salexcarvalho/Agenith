"""Domain errors for AI provider credential and catalog operations (feature 010)."""
from __future__ import annotations


class NoCredentialForProvider(Exception):
    """A model was registered/enabled against a provider with no stored credential (FR-008)."""


class OverrideNotPermitted(Exception):
    """A Workspace attempted a catalog override without granted permission (FR-013)."""


class InvalidKeyFormat(Exception):
    """A submitted API key does not match the target provider's expected format (FR-015)."""


class ProviderCredentialNotFound(Exception):
    """No credential is configured for the given provider/Organization."""


class CatalogEntryNotFound(Exception):
    """No catalog entry exists for the given id/Organization."""


class ModelNotEligible(Exception):
    """Requested provider/model is outside the caller's effective catalog (feature 011, FR-003)."""


class ProviderCallFailed(Exception):
    """Normalized provider-call failure after bounded retry exhaustion (feature 011, FR-004/FR-005).

    Never carries the raw credential value or provider auth headers.
    """

    def __init__(self, error_code: str) -> None:
        super().__init__(error_code)
        self.error_code = error_code
