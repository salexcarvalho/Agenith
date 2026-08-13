# Research: Foundation Monorepo & Infra

All decisions below are either frozen by architecture/ADR (not reopened here) or resolved to the
smallest option that satisfies the spec's functional requirements. No `NEEDS CLARIFICATION`
markers remain.

## Security review findings (post-implementation)

`agenith-security-reviewer` ran against the full diff before merge. Two findings were fixed in
code (`check_redis()` now takes a pre-built Redis client instead of the raw `REDIS_URL`, closing a
theoretical future logging risk; `RUSTFS_ENDPOINT` now validates it starts with `http://`/`https://`
at Settings construction time). Two findings were reviewed and accepted without code change,
recorded here so the reasoning isn't lost:

- **RustFS Compose healthcheck accepts any HTTP response (including 403), not just 2xx.** This
  only proves the container's HTTP listener is up — it deliberately does not validate S3
  credentials. Credential validity is exercised by `/health/ready`'s `storage.ping()` (via
  `list_buckets()`), which is the correct layer for that check. Compose healthchecks in this stack
  consistently check liveness, not full application-level correctness (the `api` service's own
  healthcheck only hits `/health/live`, not `/health/ready`, for the same reason).
- **Vite dev-server proxy falls back to `http://api:8000` when `AGENITH_API_URL` is unset.** This
  only resolves inside the Compose-managed `agenith` bridge network (private, non-routable
  externally), where `api` is the actual service DNS name — not a spoofable public host. Risk is
  operational (the fallback breaking on host setups where `api` doesn't resolve, e.g. running the
  Web container outside Compose), not a security exposure. No action needed for this feature.

CI's literal `DATABASE_URL: postgresql+psycopg://ci:ci@localhost/ci` (and matching RustFS
placeholder credentials) in `.github/workflows/ci.yml` were confirmed intentional: ephemeral,
local-to-the-CI-runner-only credentials with no real backing service, never used outside the
`pytest` step.

## Deviation discovered during implementation: `@vitejs/plugin-react` version

- **Finding**: The scaffolded `apps/web/package.json` pinned `@vitejs/plugin-react@^7.0.0`, a
  version that does not exist in the npm registry (latest published is `6.0.5`; `6.x` requires
  `vite@^8`, which conflicts with this project's pinned `vite@^7.0.0`).
- **Resolution**: Pinned to `@vitejs/plugin-react@^5.2.0`, the latest major compatible with
  `vite@^7` per its peer dependency range. `npm install` and `npm run build` (`tsc -b && vite
  build`) both succeed with this pin.
- **Rationale**: This is a scaffold defect, not a plan decision — corrected in place rather than
  deferred, since T004 (verify `package.json` dependency placement) cannot be honestly marked
  complete against a `package.json` that cannot install.

## Backend readiness check strategy

- **Decision**: `/health/ready` performs a live, synchronous check on each call: `SELECT 1` against
  PostgreSQL via the existing SQLAlchemy engine, `PING` against Redis, and a lightweight RustFS/S3
  reachability call through the storage adapter. No background poller, no cached result.
- **Deviation discovered during implementation**: the storage check was initially implemented as
  `head_bucket(RUSTFS_BUCKET)`, but this feature provisions no bucket — `RUSTFS_BUCKET` naming a
  bucket that does not yet exist is expected at this stage (bucket lifecycle belongs to
  `008-files-storage`). `head_bucket` on a non-existent bucket returns 404, which is a false
  "storage down" signal despite RustFS being fully reachable. Switched to `list_buckets()`, which
  tests endpoint reachability and credential validity without depending on any specific bucket's
  existence — the correct scope for a foundation-level readiness check.
- **Rationale**: FR-003/SC-004 require readiness to reflect an outage "within one check interval."
  A per-call check makes the interval equal to the Compose healthcheck's own `interval:`, which is
  already configured per service — no extra moving part, no cache-staleness edge case to test.
- **Alternatives considered**: Background poller updating a cached status — rejected, adds a
  second failure mode (poller itself can die/lag) and unnecessary complexity for a foundation
  feature with no real traffic yet.

## Storage access for the readiness check

- **Decision**: Add a minimal `StoragePort` interface (per Constitution VII/XIX) in
  `apps/api/src/agenith/storage/` with one boto3-backed S3-compatible adapter pointed at RustFS via
  `RUSTFS_ENDPOINT`. Readiness calls `StoragePort.ping()`, never a RustFS-specific SDK call.
- **Rationale**: `boto3` is already a declared dependency in `pyproject.toml`; RustFS is
  S3-compatible per ADR 0003. Building the port now (even though this feature has no file
  upload/download use case yet) keeps domain code vendor-free from the first commit and avoids a
  later retrofit when 008-files-storage lands.
- **Alternatives considered**: Skip the port and call boto3 directly in the health module —
  rejected, violates Constitution VII/XIX even for a "just health check" call site.

## Structured logging library

- **Decision**: `structlog` (already a declared dependency), configured once in `apps/api/src/agenith/logging.py`, JSON renderer in non-development environments, console renderer in development.
- **Rationale**: FR-012 requires machine-parseable logs; `structlog` is already in `pyproject.toml`, avoiding a new dependency. Environment-driven renderer choice keeps local dev output readable without a second library.
- **Alternatives considered**: Stdlib `logging` + custom JSON formatter — rejected, more code to
  reach the same outcome `structlog` gives for free; `loguru` — rejected, new dependency not
  already declared, no material benefit over `structlog` for this scope.

## Migration tool

- **Decision**: Alembic (already declared), one initial no-op-schema migration environment wired
  up now so every later spec adds a migration instead of inventing the migration setup.
- **Rationale**: Constitution X requires migration-first schema changes; PostgreSQL is system of
  record. This feature has no domain tables yet, but the Alembic environment (`env.py`,
  `alembic.ini`, `versions/`) must exist so 002+ specs only add versions, not scaffolding.
- **Alternatives considered**: Defer Alembic setup to 002 — rejected, "foundation" scope explicitly
  includes migration foundation per the user's plan instruction.

## Frontend i18n approach

- **Decision**: A minimal in-repo message-dictionary module (`apps/web/src/i18n/`) exporting typed
  `en-US`/`pt-BR` message maps and a `useLocale()` hook, no external i18n library.
- **Rationale**: FR-005 only requires shell-level strings sourced from a localization layer with a
  browser-locale default; the scaffold's `main.tsx` already does this inline. Extracting it into a
  small typed module satisfies the requirement without adding `react-i18next`/`formatjs`, which
  would be disproportionate to "a handful of shell strings." Full i18n tooling (pluralization,
  ICU messages, translator workflow) is deferred to `005-i18n-theme-design-system`, which owns that
  scope per the spec backlog.
- **Alternatives considered**: `react-i18next` now — rejected, new dependency, and 005 is the spec
  that owns i18n tooling decisions; introducing the real library here would preempt that spec's
  design space.

## Frontend API call for liveness status (FR-004)

- **Decision**: A single `fetch('/health/live')` on mount from the Web shell, proxied through Vite
  dev server / same-origin reverse proxy in non-dev environments, no data-fetching library.
- **Rationale**: One GET call on mount is the entire requirement; adding a library (`@tanstack/query`, SWR) for one fetch is unjustified dependency weight for a foundation shell with no other
  network calls yet.
- **Alternatives considered**: `@tanstack/query` — rejected as premature; revisit when the Web app
  has enough data-fetching surface (002+) to justify it.

## CI scope

- **Decision**: Extend existing `.github/workflows/ci.yml` jobs (`api`, `web`) rather than add new
  workflows; add `mypy` to the `api` job (already a declared dev dependency, not yet invoked) and
  keep branch-protection configuration out of this feature per the clarified FR-014.
- **Rationale**: Minimal diff, uses dependencies already declared, matches the clarified scope
  (CI runs and reports; merge-blocking is a repo-settings concern, not code).
- **Alternatives considered**: New dedicated workflow files per check — rejected, unnecessary
  fragmentation for two jobs.
