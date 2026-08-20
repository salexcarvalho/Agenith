# Implementation Plan: Google Social Login

**Branch**: `036-google-social-login` (from main) | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
Server-side OIDC code flow + PKCE behind an adapter: POST /auth/google/start issues state
(single-use, 10min, DB) + S256 challenge and returns the Google authorize URL; POST
/auth/google/callback consumes state, exchanges the code (adapter, MockTransport-testable via
the 016 build_http_client pattern), reads verified email/sub from userinfo, links or creates
the account, and opens a session with the exact cookie/CSRF contract of password login.

## Technical Context
Migration 0027 (down_revision 0021 = main's head; re-point when earlier stacks merge —
noted in the file): user_identities (unique provider+subject), oidc_states. Settings:
GOOGLE_OAUTH_CLIENT_ID/SECRET/REDIRECT_URL, default "" ⇒ 503 social_login_unavailable.
New-account password_hash = hash of a random 256-bit secret (never disclosed) ⇒ password
login yields invalid_credentials without enumeration. Audit via existing AuditWriter.

## Constitution Check
VII PASS (GoogleOidcClient adapter; endpoints only there). X PASS (additive migration).
XII PASS (audit success/failure). XIII PASS (i18n button/callback states). Security review
required (auth surface) — state single-use+TTL, PKCE S256, verified-email-only linking,
uniform 503/400/502, no enumeration. No violations.

## Project Structure
```
apps/api/migrations/versions/0027_google_social_login.py
apps/api/src/agenith/identity/domain/oidc.py                 # port + pure PKCE/state helpers
apps/api/src/agenith/identity/infrastructure/google_oidc.py  # adapter (build_http_client)
apps/api/src/agenith/identity/application/social_login.py    # start/callback use cases
apps/api/src/agenith/identity/api/router.py                  # +2 routes
apps/api/tests/identity/test_social_login.py
apps/web/src/features/auth (login button + /auth/google/callback route)
scripts/validate/check_036_social_login.py
```

## Complexity Tracking
Auth surface — the security-sensitive paths (linking rule, state consumption, no-enumeration)
each carry a dedicated test.
