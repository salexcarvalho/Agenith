# Implementation Plan: Foundation Monorepo & Infra

**Branch**: `001-foundation-monorepo-infra` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/001-foundation-monorepo-infra/spec.md`

## Summary

Deliver a working, self-hosted-ready foundation: a monorepo a contributor can clone and run via
Docker Compose with zero source edits, real liveness/readiness health checks on the FastAPI
backend, a minimal localized/themeable React Web shell that proves the Web→API network contract,
containerized PostgreSQL/Redis/RustFS with environment-isolated volumes, an Alembic migration
scaffold with no domain tables yet, structured backend logging, and a CI pipeline that lints/tests
the backend and type-checks/builds the Web app. No auth, RBAC, ideas, tasks, agents, GitHub
integration, or functional mobile app — those are later specs per the backlog.

## Technical Context

**Language/Version**: Python 3.13 (backend, per `apps/api/pyproject.toml`); TypeScript 5.8 /
Node 22 (web, per `apps/web/package.json`)

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, psycopg 3, redis-py, boto3, structlog,
uvicorn (backend — all already declared); React 19, Vite 7, `@vitejs/plugin-react` (web — all
already declared). No new dependency is introduced by this plan (see `research.md`).

**Storage**: PostgreSQL 17 (system of record, no domain tables in this feature — migration
scaffold only); Redis 8 (cache/session substrate, not source of truth); RustFS via S3-compatible
`StoragePort` (no file objects written by this feature — reachability check only).

**Testing**: pytest + pytest-asyncio (backend, already declared dev dependency); `tsc --noEmit` +
`vite build` (web type-check/build, no test runner added — no testable UI logic exists yet beyond
the shell's fetch-and-render, covered by the quickstart's manual scenario 3 and a single
component-level test per Success Criteria).

**Target Platform**: Linux server (self-hosted, Docker Compose), Linux/WSL2/macOS for local dev.

**Project Type**: Web application (API + Web), modular monolith — matches architecture doc's
"Option 2" shape but under the existing `apps/api` + `apps/web` naming already scaffolded.

**Performance Goals**: Not applicable — this feature carries no user-facing business logic to
benchmark. SC-001's 10-minute bootstrap budget is the only timing target, and it is an operational
(Docker pull/build time), not runtime-performance, concern.

**Constraints**: No microservices (Constitution VI); no vendor SDK in domain code (Constitution
VII/XIX — enforced here via `StoragePort`); no source edit required to move between environments
(FR-016); Docker Compose only, no Kubernetes (PRD out-of-scope §28).

**Scale/Scope**: Single self-hosted deployment per environment; no concurrent-user target in this
feature (no domain traffic exists yet).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Applies here? | Compliance |
|---|---|---|
| I. Spec-Driven Development | Yes | spec.md → clarify → this plan, in order. Pass. |
| II. Humans own project decisions | Yes | No AI/agent runtime exists in this feature; N/A beyond "don't build one." Pass. |
| III. Human-in-the-loop | No | No approval-requiring action in this feature (no external/destructive/security-sensitive side effect). N/A. |
| IV. Tenant/project isolation | No | No tenancy data model exists yet (003+). N/A. |
| V. API-first architecture | Yes | Web shell consumes the API's health contract over HTTP, not a shared-only client library. Pass. |
| VI. Modular monolith before microservices | Yes | Single `agenith-api` deployable; no service extraction. Pass. |
| VII. Domain rules vendor-free | Yes | `StoragePort` abstracts RustFS/boto3 (research.md); no direct RustFS/GitHub/AI-provider SDK import in domain code (none of those exist yet, but the port is built now to not violate this on first contact). Pass. |
| VIII. Administrator-governed AI | No | No AI Gateway/model catalog in this feature. N/A. |
| IX. Agents/skills controlled | No | No agent/skill runtime in this feature. N/A. |
| X. Migration-first data changes | Yes | Alembic environment scaffolded now; no schema exists to migrate yet, so no version file with real DDL is created — scaffold only, honestly reflecting "no domain data yet." Pass. |
| XI. Security by default | Yes | Secrets never committed (`.env.example` has placeholders only); startup fails without required secrets (FR-010). Pass. |
| XII. Auditability | No | No sensitive mutation exists in this feature to audit. N/A. |
| XIII. i18n from first UI | Yes | Web shell ships `en-US`/`pt-BR` from the first commit (FR-005). Pass. |
| XIV. Accessible light/dark UI | Yes | Light/dark/system theme in the shell (FR-006); focus/contrast basics apply even to two buttons. Pass. |
| XV. Docker-first self-hosting | Yes | Base + 4 overlays, no source edit across environments (FR-008/016). Pass. |
| XVI. Quality gates | Yes | CI runs backend lint/test + web type-check/build on every PR (FR-013/014); RBAC negative-path tests N/A (no RBAC exists yet). Pass. |
| XVII. Backward-compatible contracts | Yes | `/health/live`, `/health/ready` are new, not breaking anything existing. Pass. |
| XVIII. GitHub source-of-truth | No | No GitHub integration in this feature. N/A. |
| XIX. S3-compatible storage contract | Yes | Same `StoragePort` as VII. Pass. |
| XX. Docs evolve with the system | Yes | This plan + spec are the doc update for this change; no ADR/architecture doc changes needed since nothing here contradicts a frozen decision. Pass. |

**Result**: No violations. No entries required in Complexity Tracking.

## Project Structure

### Documentation (this feature)

```text
specs/001-foundation-monorepo-infra/
├── plan.md              # this file
├── research.md           # Phase 0 output
├── data-model.md         # Phase 1 output
├── quickstart.md         # Phase 1 output
├── contracts/
│   └── health-api.md     # Phase 1 output
└── tasks.md              # Phase 2 output (/speckit-tasks — not created here)
```

### Source Code (repository root)

Reuses the monorepo layout already scaffolded; this feature fills it in, it does not restructure
it.

```text
apps/
├── api/
│   ├── src/agenith/
│   │   ├── main.py            # FastAPI app; wires health router
│   │   ├── config.py           # pydantic-settings env config (NEW)
│   │   ├── logging.py          # structlog setup (NEW)
│   │   ├── health/             # liveness/readiness router + checks (NEW)
│   │   │   ├── router.py
│   │   │   └── checks.py
│   │   ├── storage/            # StoragePort + S3/RustFS adapter (NEW)
│   │   │   ├── port.py
│   │   │   └── s3_adapter.py
│   │   ├── db/                 # SQLAlchemy engine/session wiring (NEW)
│   │   │   └── session.py
│   │   └── worker.py           # existing placeholder, unchanged
│   ├── migrations/             # Alembic environment (NEW)
│   │   ├── env.py
│   │   └── versions/           # empty in this feature
│   ├── alembic.ini              # NEW
│   └── tests/
│       ├── test_health.py       # existing, extended for readiness cases
│       └── test_storage_port.py # NEW
├── web/
│   └── src/
│       ├── main.tsx             # existing, refactored to use i18n module + API status
│       ├── i18n/                # message maps + useLocale hook (NEW)
│       │   ├── messages.ts
│       │   └── useLocale.ts
│       ├── theme/                # theme toggle + system-preference detection (NEW)
│       │   └── useTheme.ts
│       └── api/
│           └── health.ts         # fetch('/health/live') helper (NEW)
└── mobile/
    └── app/.gitkeep               # unchanged placeholder — no mobile work (FR-015)
```

**Structure Decision**: Web application shape (API + Web, two deployables sharing one repo,
already scaffolded as `apps/api` + `apps/web`), consistent with the architecture doc's module
boundaries. No new top-level directory is introduced; this feature only adds files inside the
existing `apps/api/src/agenith/*` and `apps/web/src/*` trees plus the Alembic scaffold. `packages/*`
and `config/*` are not touched — they belong to later specs (API contracts/design tokens, AI/agent
config) and have no foundation-level dependency yet.

## Testing Strategy

- **Backend unit/integration** (pytest): extend `test_health.py` to cover
  `/health/live` always-200 regardless of dependency state, `/health/ready` 200-when-all-ok and
  503-with-correct-failing-key-when-one-dependency-down (mock/stub the failing dependency, do not
  require a real outage in the test); add `test_storage_port.py` asserting the port's `ping()`
  contract without hard-coding boto3/RustFS specifics into the test's assertions (Constitution
  VII: the test should still pass if the adapter changes, as long as the port contract holds).
- **Backend migrations**: a single test asserting `alembic upgrade head` / `alembic downgrade
  base` run cleanly against a disposable test database — proves the scaffold works even with zero
  domain versions.
- **Web**: `tsc --noEmit` and `vite build` as the CI gate (FR-014); one component-level test for
  the health-status fetch-and-render behavior (success and failure paths) using the existing
  toolchain's test runner if configured, otherwise deferred to whichever spec first introduces a
  web test runner — do not add a new test framework dependency solely for this one component.
- **Manual/e2e**: `quickstart.md` — the six scenarios there are the acceptance-scenario-level
  verification and are run manually (or scripted later) since no product test framework exists yet
  to automate a full-stack Compose scenario.
- **Negative paths required by Constitution XVI**: missing-secret startup failure (quickstart
  scenario 5), dependency-down readiness (scenario 2), API-unreachable Web render (scenario 3) —
  all three are explicitly covered because they are this feature's only "denied/failure" paths;
  there is no RBAC yet to test allow/deny against.

## Complexity Tracking

No Constitution Check violations. Table intentionally omitted.
