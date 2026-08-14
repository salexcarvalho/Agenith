# Implementation Plan: Identity & Authentication

**Branch**: `002-identity-authentication` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/002-identity-authentication/spec.md`

## Summary

Deliver account registration with email verification, login/logout with cookie-based sessions
(24h idle expiry), password reset via single-use hashed tokens (1h TTL), session listing/revoke,
login rate-limiting (5 attempts/15min via Redis), and audit logging of every security-relevant
auth event — all against a new `identity` backend module and a minimal Web auth UI in `en-US`/
`pt-BR`. First feature to create real PostgreSQL domain tables and the first real Alembic
migration. No RBAC, no org/workspace/project, no SSO — those are explicitly out of scope per the
clarified spec.

## Technical Context

**Language/Version**: Python 3.13 (backend); TypeScript 5.8 / Node 22 (web) — unchanged from `001`.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, redis-py (all from `001`, reused as-is).
New: `argon2-cffi` (password hashing, research.md) — the only new backend dependency. No new web
dependency: session cookie handling uses the browser's native cookie jar via `fetch(...,
{credentials: 'include'})`, no auth client library needed for this feature's scope.

**Storage**: PostgreSQL (new tables: `users`, `email_verification_tokens`,
`password_reset_tokens`, `sessions`, `auth_audit_events` — data-model.md); Redis (ephemeral
rate-limit counters only, non-authoritative per Constitution X).

**Testing**: pytest + pytest-asyncio (backend, from `001`) covering unit (password policy, token
hashing) and integration (full HTTP flows via `TestClient` against a test database) levels; no new
web test runner introduced (same deferral as `001`'s research.md — 005+ owns that tooling
decision).

**Target Platform**: Linux server (self-hosted, Docker Compose) — unchanged from `001`.

**Project Type**: Web application (API + Web), modular monolith — unchanged from `001`; this
feature adds the `identity` module inside the existing `apps/api/src/agenith/` tree and an `auth`
feature area inside `apps/web/src/`.

**Performance Goals**: Not a throughput-sensitive feature at this stage (no concurrent-user target
specified); Argon2id parameters tuned for ~250ms verification time per research.md, which is the
relevant "performance" constraint here (hashing cost is deliberately non-trivial by design).

**Constraints**: No vendor SDK in domain code (Constitution VII) — SMTP goes through a minimal
`NotificationPort`-shaped interface (research.md), not directly in identity use cases. Passwords/
tokens never stored or logged in readable form (FR-017). Authorization enforced server-side
(Constitution IV/V) — every protected endpoint validates the session itself, never trusts a
client-supplied identity claim.

**Scale/Scope**: Single self-hosted deployment; no specific concurrent-session-count target in
this feature (foundation-level, not a load-tested milestone).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Applies here? | Compliance |
|---|---|---|
| I. Spec-Driven Development | Yes | spec.md → clarify (4 decisions) → this plan, in order. Pass. |
| II. Humans own project decisions | Yes | No AI/agent runtime in this feature; N/A beyond "don't build one." Pass. |
| III. Human-in-the-loop | No | No approval-requiring action in this feature (registration/login/reset are user-initiated, not agent-initiated). N/A. |
| IV. Tenant/project isolation | No | No Organization/Workspace/Project exists yet (003+ introduces tenancy); User has no tenant scope to isolate yet. N/A. |
| V. API-first architecture | Yes | Web auth UI consumes the same `/auth/*` HTTP contract a future Mobile client would use (contracts/auth-api.md); no auth business rule lives only in the Web client. Pass. |
| VI. Modular monolith before microservices | Yes | New `identity` module inside the existing monolith, no service extraction. Pass. |
| VII. Domain rules vendor-free | Yes | Email sending goes through a minimal `NotificationPort`-shaped interface (research.md), not direct `smtplib` calls inside use cases; `argon2-cffi` is a domain-appropriate cryptographic primitive, not a "vendor" in the ports/adapters sense (same treatment as using a crypto library is not itself a vendor coupling). Pass. |
| VIII. Administrator-governed AI | No | No AI Gateway/model catalog touched by this feature. N/A. |
| IX. Agents/skills controlled | No | No agent/skill runtime in this feature. N/A. |
| X. Migration-first data changes | Yes | First real Alembic migration in the project, creating the 5 tables in data-model.md; PostgreSQL is system of record for all of them; Redis holds only the ephemeral rate-limit counter, never authoritative state. Pass. |
| XI. Security by default | Yes | Argon2id hashing (research.md), rate limiting (FR-018), hashed tokens (FR-017), CSRF protection for cookie-based mutation (research.md), audit coverage (FR-018/SC-004) — all explicitly designed in. Pass. |
| XII. Auditability | Yes | `auth_audit_events` table (data-model.md) covers every security-relevant action named in FR-018. Pass. |
| XIII. i18n from first UI | Yes | FR-020/SC-005 require `en-US`/`pt-BR` for all auth-facing text from this feature's first commit. Pass. |
| XIV. Accessible light/dark UI | Yes | Auth screens are new Web UI surface; reuse `001`'s theme hook (`useTheme`) rather than introducing a second theming mechanism. Pass. |
| XV. Docker-first self-hosting | No | This feature adds no new deployable/service/Compose change — it's code inside the existing `api`/`web` containers from `001`. N/A (nothing to violate or satisfy beyond what `001` already established). |
| XVI. Quality gates | Yes | Backend unit + integration tests planned (Testing Strategy below) including the 3 required negative paths: wrong credentials, unverified-account login, expired/used token. Pass. |
| XVII. Backward-compatible contracts | Yes | `/auth/*` endpoints are new, not breaking anything existing. Pass. |
| XVIII. GitHub source-of-truth | No | Not touched by this feature. N/A. |
| XIX. S3-compatible storage contract | No | No file/object storage use case in this feature. N/A. |
| XX. Docs evolve with the system | Yes | This plan + spec are the doc update; `docs/architecture/ARCHITECTURE.md`'s `identity` module boundary is realized here, no contradiction to reconcile. Pass. |

**Result**: No violations. No entries required in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/002-identity-authentication/
├── plan.md              # this file
├── research.md           # Phase 0 output
├── data-model.md         # Phase 1 output
├── quickstart.md         # Phase 1 output
├── contracts/
│   └── auth-api.md       # Phase 1 output
└── tasks.md              # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

Extends the `001` monorepo layout; no new top-level directory.

```text
apps/
├── api/
│   ├── src/agenith/
│   │   ├── identity/                    # NEW module
│   │   │   ├── api/
│   │   │   │   └── router.py            # /auth/* FastAPI routes
│   │   │   ├── application/
│   │   │   │   ├── register.py
│   │   │   │   ├── verify_email.py
│   │   │   │   ├── login.py
│   │   │   │   ├── logout.py
│   │   │   │   ├── password_reset.py
│   │   │   │   └── sessions.py
│   │   │   ├── domain/
│   │   │   │   ├── entities.py          # User, Session, tokens (dataclasses)
│   │   │   │   ├── password_policy.py
│   │   │   │   └── errors.py
│   │   │   └── infrastructure/
│   │   │       ├── models.py             # SQLAlchemy ORM models
│   │   │       ├── repository.py
│   │   │       ├── rate_limiter.py       # Redis-backed
│   │   │       └── audit.py
│   │   ├── notifications/                # NEW, minimal — email port only
│   │   │   ├── port.py                   # NotificationPort (send_email)
│   │   │   └── smtp_adapter.py
│   │   └── main.py                       # existing, wires identity router
│   ├── migrations/versions/
│   │   └── <rev>_identity_tables.py      # NEW — first real migration
│   └── tests/
│       ├── identity/
│       │   ├── test_register.py
│       │   ├── test_verify_email.py
│       │   ├── test_login.py
│       │   ├── test_password_reset.py
│       │   ├── test_sessions.py
│       │   ├── test_rate_limit.py
│       │   └── test_password_policy.py
│       └── notifications/
│           └── test_smtp_adapter.py
└── web/
    └── src/
        ├── auth/                          # NEW
        │   ├── api/
        │   │   └── authClient.ts          # fetch wrappers for /auth/*
        │   ├── pages/
        │   │   ├── RegisterPage.tsx
        │   │   ├── VerifyEmailPage.tsx
        │   │   ├── LoginPage.tsx
        │   │   ├── ForgotPasswordPage.tsx
        │   │   ├── ResetPasswordPage.tsx
        │   │   └── SessionsPage.tsx
        │   └── i18n/
        │       └── messages.ts            # extends 001's i18n pattern, auth-scoped keys
        └── main.tsx                        # existing, gains routing to auth pages
```

**Structure Decision**: Same Web application shape as `001` (API + Web, two deployables, one
repo). This feature adds the `identity` module (per `ARCHITECTURE.md`'s module boundary list)
inside `apps/api/src/agenith/` following the established `api/application/domain/infrastructure`
layering, plus a minimal `notifications` module (email-only slice, full notification center
deferred to `017`). `apps/mobile` is untouched — mobile auth is `018+`.

## Testing Strategy

- **Backend unit**: `password_policy.py` (all 4 character-class rules + length, table-driven);
  token hashing/expiry logic in isolation (no DB); rate-limiter logic against a fake/stub Redis
  client (contract-level, mirroring `001`'s `test_storage_port.py` pattern — test the interface,
  not a specific Redis behavior quirk).
- **Backend integration** (pytest + `TestClient` + real test DB, following `001`'s
  `test_migrations.py` pattern for DB-backed tests): full HTTP flows per quickstart.md's 7
  scenarios, including all 3 Constitution XVI-required negative paths:
  1. Wrong password → 401, generic message (FR-005).
  2. Unverified account login → 403 `email_not_verified` (FR-003).
  3. Expired/used verification or reset token → 400, generic message (FR-013).
  4. (Additional, feature-specific) Rate-limit exceeded → 429 after 5 failed attempts (FR-018).
  5. (Additional) Cross-user session revoke attempt → 403/404, not 200 (contracts/auth-api.md's
     session-ownership guarantee).
- **Audit coverage test**: after running the full happy-path flow (register → verify → login →
  reset → logout), assert exactly one `AuthAuditEvent` row exists per action, matching SC-004.
- **i18n**: parametrized test asserting the same error condition (e.g., wrong password) returns
  the correct localized message string for both `en-US` and `pt-BR` `Accept-Language` values.
- **Manual/e2e**: `quickstart.md`'s 7 scenarios, run against a live `001`-provisioned stack before
  this feature is considered done — same discipline as `001`'s quickstart validation.

## Complexity Tracking

No Constitution Check violations. Table intentionally omitted.
