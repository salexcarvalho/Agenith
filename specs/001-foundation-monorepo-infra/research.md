# Research: Foundation Monorepo & Infra

All decisions below are either frozen by architecture/ADR (not reopened here) or resolved to the
smallest option that satisfies the spec's functional requirements. No `NEEDS CLARIFICATION`
markers remain.

## Backend readiness check strategy

- **Decision**: `/health/ready` performs a live, synchronous check on each call: `SELECT 1` against
  PostgreSQL via the existing SQLAlchemy engine, `PING` against Redis, and a lightweight RustFS/S3
  reachability call (bucket-exists / `head_bucket` through the storage adapter). No background
  poller, no cached result.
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
