"""i18n coverage (FR-020/SC-005).

Localization for this feature lives entirely in the Web layer
(apps/web/src/auth/i18n/messages.ts) — backend responses use stable,
language-neutral error codes only (Constitution XIII: "Internal identifiers/error
codes remain stable and language-neutral"), never localized text. This test verifies
the backend side of that contract: every `error.code` this API can return is one of
the fixed, English-identifier set the Web client's `authErrorMessageKey` mapping
expects — not a parametrized Accept-Language response test, since the backend has no
such behavior to test (there is no web test runner yet to exercise the Web-side
translation table directly; see apps/web/src/auth/i18n/messages.ts for that mapping
and the CI TODO in .github/workflows/ci.yml about adding one).
"""

KNOWN_ERROR_CODES = {
    "invalid_credentials",
    "email_not_verified",
    "token_invalid",
    "password_policy_violation",
    "rate_limited",
}


def test_register_password_policy_violation_uses_known_error_code(client) -> None:
    response = client.post("/auth/register", json={"email": "i18n1@example.com", "password": "weak"})
    assert response.json()["detail"]["error"]["code"] in KNOWN_ERROR_CODES


def test_login_invalid_credentials_uses_known_error_code(client) -> None:
    response = client.post(
        "/auth/login", json={"email": "nonexistent@example.com", "password": "whatever"}
    )
    assert response.json()["detail"]["error"]["code"] in KNOWN_ERROR_CODES


def test_verify_email_invalid_token_uses_known_error_code(client) -> None:
    response = client.post("/auth/verify-email", json={"token": "bogus"})
    assert response.json()["detail"]["error"]["code"] in KNOWN_ERROR_CODES
