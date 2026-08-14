# Research: Identity & Authentication

All security-parameter decisions (session TTL, token TTL, password policy, rate-limit thresholds)
were already resolved by human clarification and are recorded in `spec.md`'s Clarifications
section — not re-derived here. This file covers implementation-strategy decisions.

## Session transport mechanism

- **Decision**: HttpOnly, Secure, SameSite=Lax cookie carrying an opaque session identifier for
  the Web client. CSRF protection via double-submit token (a non-HttpOnly `csrf_token` cookie
  whose value must also be sent in an `X-CSRF-Token` header on state-changing requests) for
  cookie-authenticated mutations. The same login/refresh response body also returns the session
  token as JSON for non-browser clients (mobile, in a later spec), which store it via native
  secure storage instead of a cookie.
- **Rationale**: `docs/architecture/SECURITY.md` under Identity explicitly requires a "secure
  cookie/token transport strategy" and under Web/API requires "CSRF protection if cookies are
  used for authenticated mutation" — this is an anticipated, not new, architectural concern.
  HttpOnly cookies are not readable by JavaScript, closing the main XSS-driven session-theft
  vector that a `localStorage`-held bearer token would leave open for the Web client. Self-hosted
  Agenith deployments serve Web and API same-site behind one reverse proxy per
  `docs/architecture/DEPLOYMENT.md`, so `SameSite=Lax` is sufficient without needing cross-site
  cookie relaxation.
- **Alternatives considered**: Bearer token in `Authorization` header stored in browser memory/
  `localStorage` — rejected as the sole mechanism because it reintroduces the exact XSS-token-theft
  risk `SECURITY.md` flags, and provides no advantage over cookies for a same-site deployment.
  Bearer-only was kept as the mechanism for future non-browser clients (mobile), where cookies
  don't apply and native secure storage plays the equivalent role.
- **Constitution/architecture impact**: None — API-first (Constitution V) is preserved because the
  API's authentication contract is the session token itself; cookie vs. header is just how the Web
  client happens to carry it back on each request. No ADR needed; this is the operational choice
  `SECURITY.md` already anticipated, not a new architectural dependency.
- **Implementation note**: The `agenith_csrf` double-submit cookie is set at login and required
  (via `verify_csrf` in `identity/api/dependencies.py`) on the cookie-authenticated mutating
  endpoints (`/auth/logout`, `/auth/logout-all`, `DELETE /auth/sessions/{id}`) — see
  `contracts/auth-api.md`'s "CSRF contract" section. `GET /auth/sessions` is read-only and exempt;
  `/auth/register`, `/auth/login`, `/auth/password-reset/*` are exempt because they are not yet
  cookie-authenticated at the point they run.

## Password hashing algorithm

- **Decision**: `argon2id` via the `argon2-cffi` library, with parameters following OWASP's
  current baseline recommendation (memory-hard, tuned for ~250ms verification on typical
  self-hosted hardware).
- **Rationale**: Constitution XI and PRD §27 both require "password hashing using a modern
  memory-hard algorithm" — Argon2id is the current reference algorithm for this requirement
  (winner of the Password Hashing Competition, recommended by OWASP over bcrypt/scrypt for new
  systems). `argon2-cffi` is a new dependency; justified because no memory-hard hashing library
  exists in the `001` dependency set and this is a Constitution-mandated control, not optional.
- **Alternatives considered**: `bcrypt` — rejected, not memory-hard, weaker against GPU/ASIC
  attack than Argon2id; stdlib `hashlib.scrypt` — rejected, avoids a new dependency but has a
  markedly worse ergonomics/parameter-tuning story than a purpose-built Argon2 binding for this
  exact use case.

## Token generation (verification/reset)

- **Decision**: Cryptographically random 32-byte token (`secrets.token_urlsafe(32)`), stored as a
  SHA-256 hash in the database (never the raw token), with the raw token only ever appearing in
  the outbound email and the one-time verification/reset request.
- **Rationale**: FR-017 requires tokens never be stored in a directly readable form. Hashing the
  token before storage means a database read (or leak) does not hand out usable tokens, mirroring
  how passwords are handled. `secrets` (stdlib) needs no new dependency.
- **Alternatives considered**: Storing the raw token with a short TTL as the only protection —
  rejected, directly violates FR-017's "never store... in a directly readable form."

## Email delivery for verification/reset

- **Decision**: Reuse the `.env.example`-declared SMTP configuration (`SMTP_HOST`, `SMTP_PORT`,
  `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, already present since `001`) through a minimal
  `NotificationPort`-shaped email sender in `apps/api/src/agenith/notifications/`, using Python's
  stdlib `smtplib` + `email.message` — no new dependency.
- **Rationale**: PRD §21/ADR 0010 establish `NotificationPort` as the abstraction email must go
  through; `apprise` is already a declared dependency (from `001`) and supports SMTP, but since
  `017-notification-center-email` is the feature that owns the full notification center, this
  feature builds only the minimal port interface + one adapter it needs (email), without
  prematurely building push/in-app channels that belong to `017`.
- **Alternatives considered**: Import `smtplib` directly in the auth use cases — rejected, violates
  Constitution VII (no direct vendor/protocol coupling in domain code) even for something as simple
  as SMTP; a port keeps `017` free to swap the adapter later without touching auth code.

## Rate-limiting mechanism

- **Decision**: Redis-backed fixed-window counter (`INCR` + `EXPIRE`) keyed by
  `auth:login_attempts:{email}`, incremented on each failed login, read before processing a login
  attempt, blocking when the count exceeds 5 within the current 15-minute window.
- **Rationale**: Constitution X designates Redis for non-authoritative ephemeral/async concerns —
  rate-limit counters are exactly that (losing them on Redis restart degrades to "no rate limit
  temporarily," not a security or data-integrity failure). `redis-py` is already a declared
  dependency from `001`. A fixed window is simpler to reason about and test than a sliding window
  and is sufficient for the clarified 5-in-15-minutes threshold.
- **Alternatives considered**: PostgreSQL-backed counter — rejected, adds write load to the system
  of record for a purely ephemeral concern, contradicting Constitution X's Redis/Postgres role
  split. In-process (single-instance) memory counter — rejected, does not survive process restart
  or work correctly if the API ever runs more than one replica.

## Audit event storage

- **Decision**: New `auth_audit_events` PostgreSQL table (not Redis, not a log-only signal),
  written synchronously in the same transaction as the triggering auth action where feasible.
- **Rationale**: Constitution X: PostgreSQL is system of record; Constitution XII requires
  sensitive mutations/decisions to be traceable through stable identifiers and timestamps — an
  ephemeral or log-only audit trail would not satisfy "retained for security review" (spec's
  AuthAuditEvent entity description) as durably as a queryable table.
- **Alternatives considered**: Structured log line only (via the `structlog` setup from `001`) —
  rejected as the sole mechanism; logs remain useful for operational debugging but are not a
  queryable, retained security record on their own. Both are done: audit table for the record,
  structured log line for operational visibility, no contradiction.

## Backend module boundary

- **Decision**: New `identity` module under `apps/api/src/agenith/identity/` following the
  `api/application/domain/infrastructure` layering from `docs/architecture/ARCHITECTURE.md`,
  reusing `agenith.db.session`, `agenith.config.Settings`, and `agenith.logging` from `001`.
- **Rationale**: `identity` is already named as a module boundary in `ARCHITECTURE.md`'s Backend
  module boundaries list — this feature is that module's first implementation, not a new
  architectural surface.
