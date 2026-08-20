# Tasks: Google Social Login

## Phase 1: Setup
- [X] T001 Settings GOOGLE_OAUTH_* (default "") in apps/api/src/agenith/config.py

## Phase 2: Foundational
- [X] T002 Migration 0027: user_identities + oidc_states in apps/api/migrations/versions/
- [X] T003 domain/oidc.py: PKCE S256 + state helpers, OidcIdentity dataclass; infrastructure/google_oidc.py adapter (exchange_code → verified email/sub) in apps/api/src/agenith/identity/
- [X] T004 [P] Unit tests: PKCE/state helpers in apps/api/tests/identity/test_oidc_domain.py

## Phase 3: US1+US2
- [X] T005 [US1] social_login.py: start (persist state) + callback (consume state, exchange, link-or-create per FR-003/004, session) in apps/api/src/agenith/identity/application/social_login.py
- [X] T006 [US1] Routes POST /auth/google/start + /auth/google/callback (503 unconfigured, 400 invalid_state, 502 provider_error; login cookie contract) in apps/api/src/agenith/identity/api/router.py
- [X] T007 [P] [US1] Tests: new account, link verified, existing identity, unverified google email, unverified agenith email, deactivated, invalid/replayed state, unconfigured 503, provider failure 502, no password login for social account in apps/api/tests/identity/test_social_login.py
- [ ] T008 [US1] Web: Google button on Login + /auth/google/callback page + i18n in apps/web/src/features/auth/
- [ ] T009 [P] [US1] Web tests in apps/web/tests/auth/GoogleLogin.test.tsx

## Phase 4: Polish
- [ ] T010 [P] check_036_social_login.py registered in scripts/validate/run.py
- [ ] T011 Full gates + quickstart + security review notes in plan
