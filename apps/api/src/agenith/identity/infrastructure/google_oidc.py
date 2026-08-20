"""Feature 036 — Google OIDC adapter (the only place Google endpoints appear).

Follows 016's GithubClient shape: module-level `build_http_client` so tests stub the
transport with httpx.MockTransport. The code flow is server-to-server; identity comes from
the userinfo endpoint over TLS after the code exchange (spec assumption — no local id_token
parsing in this phase).
"""
from __future__ import annotations

from urllib.parse import urlencode

import httpx

from agenith.identity.domain.oidc import OidcIdentity, OidcProviderError

_AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
_TOKEN_URL = "https://oauth2.googleapis.com/token"
_USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"


def build_http_client(transport: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(transport=transport, timeout=10.0)


class GoogleOidcClient:
    def authorization_url(self, client_id: str, redirect_url: str, state: str, code_challenge: str) -> str:
        query = urlencode(
            {
                "client_id": client_id,
                "redirect_uri": redirect_url,
                "response_type": "code",
                "scope": "openid email",
                "state": state,
                "code_challenge": code_challenge,
                "code_challenge_method": "S256",
                "access_type": "online",
                "prompt": "select_account",
            }
        )
        return f"{_AUTHORIZE_URL}?{query}"

    def exchange_code(
        self, client_id: str, client_secret: str, redirect_url: str, code: str, code_verifier: str
    ) -> OidcIdentity:
        with build_http_client() as client:
            try:
                token_response = client.post(
                    _TOKEN_URL,
                    data={
                        "client_id": client_id,
                        "client_secret": client_secret,
                        "redirect_uri": redirect_url,
                        "grant_type": "authorization_code",
                        "code": code,
                        "code_verifier": code_verifier,
                    },
                )
            except httpx.HTTPError as exc:
                raise OidcProviderError("token exchange failed") from exc
            if token_response.status_code != 200:
                raise OidcProviderError(f"token endpoint returned {token_response.status_code}")
            access_token = token_response.json().get("access_token")
            if not access_token:
                raise OidcProviderError("token response missing access_token")

            try:
                userinfo_response = client.get(
                    _USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}
                )
            except httpx.HTTPError as exc:
                raise OidcProviderError("userinfo failed") from exc
            if userinfo_response.status_code != 200:
                raise OidcProviderError(f"userinfo returned {userinfo_response.status_code}")
            data = userinfo_response.json()

        subject = data.get("sub")
        email = data.get("email")
        if not subject or not email:
            raise OidcProviderError("userinfo missing sub/email")
        return OidcIdentity(
            subject=str(subject),
            email=str(email).lower(),
            email_verified=bool(data.get("email_verified", False)),
        )
