# Data Model: Identity & Authentication

First feature to introduce real domain tables (Constitution X: PostgreSQL system of record,
migration-first). All tables live in the `identity` module's `infrastructure` layer.

## User

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `email` | citext/varchar, unique, not null | Case-insensitive uniqueness (Postgres `citext` or a normalized-lowercase unique index) |
| `password_hash` | text, not null | Argon2id hash; never the raw password (FR-017) |
| `email_verified_at` | timestamptz, nullable | `NULL` = unverified; set once on verification (FR-003) |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

No organization/workspace/project foreign key yet — added starting in `003` (spec Assumptions).

## EmailVerificationToken

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `user_id` | UUID, FK → User, not null | |
| `token_hash` | text, unique, not null | SHA-256 of the raw token (research.md) |
| `expires_at` | timestamptz, not null | Issuance + 1 hour (FR-002) |
| `used_at` | timestamptz, nullable | Set on successful verification; a used token is never valid again |
| `created_at` | timestamptz, not null | |

**Lifecycle**: issuing a new token for the same `user_id` invalidates (deletes or marks used) any
prior unused token for that user, per Edge Cases ("only the newest token is valid").

## PasswordResetToken

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `user_id` | UUID, FK → User, not null | |
| `token_hash` | text, unique, not null | SHA-256 of the raw token |
| `expires_at` | timestamptz, not null | Issuance + 1 hour (FR-011) |
| `used_at` | timestamptz, nullable | Set on successful reset; single-use (FR-012/FR-013) |
| `created_at` | timestamptz, not null | |

## Session

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | Value carried by the session cookie/token |
| `user_id` | UUID, FK → User, not null | |
| `created_at` | timestamptz, not null | |
| `last_used_at` | timestamptz, not null | Updated on each authenticated request; drives the 24h idle expiry (FR-009) |
| `revoked_at` | timestamptz, nullable | `NULL` = active; set on logout/revoke/password-reset cascade |
| `client_descriptor` | text, nullable | Derived from request `User-Agent` (spec Assumptions) — display-only, not a security control |

**State transitions**: `active` → `revoked` (logout, explicit revoke, or password-reset cascade
per FR-014) or `active` → implicitly expired (read-time check: `now() - last_used_at > 24h`, no
separate expiry job required — same interval-based-check pattern used for readiness in `001`).

## AuthAuditEvent

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `user_id` | UUID, FK → User, nullable | Nullable because a failed login attempt for a non-existent email still needs auditing without a real User row |
| `event_type` | text, not null | One of: `registration`, `login_success`, `login_failure`, `logout`, `logout_all`, `password_reset_requested`, `password_reset_completed`, `session_revoked`, `rate_limit_blocked` |
| `occurred_at` | timestamptz, not null | |
| `metadata` | jsonb, nullable | Non-sensitive context only (e.g., which session_id was revoked) — never a password or raw token |

## Redis keys (ephemeral, not authoritative — Constitution X)

| Key pattern | Purpose | TTL |
|---|---|---|
| `auth:login_attempts:{email}` | Failed-login counter for rate-limiting (FR-018) | 15 minutes, reset on window expiry |

## Validation rules (from Functional Requirements)

- `User.email`: valid email format, unique case-insensitively (FR-004).
- `User.password_hash`: source password must satisfy the policy before hashing — min 8 chars,
  ≥1 uppercase, ≥1 lowercase, ≥1 number, ≥1 symbol (FR-001, FR-012).
- `EmailVerificationToken`/`PasswordResetToken`: valid only when `used_at IS NULL AND expires_at >
  now()` (FR-002/FR-011/FR-012/FR-013).
- `Session`: valid only when `revoked_at IS NULL AND now() - last_used_at <= 24h` (FR-009).
