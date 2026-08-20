# Quickstart — Google Social Login (036)

## Scenario 1 — Entry (US1)
Login screen shows "Continuar com Google" → start returns Google authorize URL (state+PKCE).
Stubbed callback: new email → account created verified + session; existing verified email →
identity linked, same account; second login via identity → direct session.

## Scenario 2 — Protections (US2)
Unknown/replayed state → 400 invalid_state, zero effects. Unset GOOGLE_OAUTH_* → 503 on both
routes. Provider exchange failure → 502, zero effects. Unverified Google email → 403, zero
effects. Password login on a social-created account → 401 invalid_credentials (no enumeration).

## Expected Outcome
`scripts/validate/run.py 036` green (unconfigured 503 live; token exchange stubbed in
integration tests — same split as other external providers).
