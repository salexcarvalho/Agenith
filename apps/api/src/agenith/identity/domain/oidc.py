"""Feature 036 — OIDC domain: PKCE/state helpers and the provider port.

Pure helpers + a Protocol; provider endpoints live only in the infrastructure adapter
(Constitution VII).
"""
from __future__ import annotations

import base64
import hashlib
import secrets
from dataclasses import dataclass
from typing import Protocol

STATE_TTL_SECONDS = 600


def generate_state() -> str:
    return secrets.token_urlsafe(32)


def generate_code_verifier() -> str:
    return secrets.token_urlsafe(48)


def code_challenge_s256(verifier: str) -> str:
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


@dataclass(frozen=True)
class OidcIdentity:
    subject: str
    email: str
    email_verified: bool


class OidcProviderError(Exception):
    """The provider rejected the exchange or returned an unusable response."""


class OidcProviderPort(Protocol):
    def authorization_url(self, client_id: str, redirect_url: str, state: str, code_challenge: str) -> str: ...

    def exchange_code(
        self, client_id: str, client_secret: str, redirect_url: str, code: str, code_verifier: str
    ) -> OidcIdentity: ...
