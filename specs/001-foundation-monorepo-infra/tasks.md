---

description: "Task list template for feature implementation"
---

# Tasks: Foundation Monorepo & Infra

**Input**: Design documents from `/specs/001-foundation-monorepo-infra/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/health-api.md, quickstart.md

**Tests**: Included — spec.md's Edge Cases and Constitution XVI (negative-path tests) require the
three failure paths (missing secret, dependency-down readiness, API-unreachable Web render) to be
tested, and plan.md's Testing Strategy specifies exact test files.

**Organization**: Tasks are grouped by user story (US1/US2/US3, priority order from spec.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1 (P1, local bootstrap), US2 (P2, multi-environment), US3 (P3, CI)

## Path Conventions

Web application shape, already scaffolded: `apps/api/src/agenith/`, `apps/api/tests/`,
`apps/web/src/`. No new top-level directory (per plan.md Structure Decision).

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Nothing story-specific — just make the existing scaffold buildable/runnable as-is.

- [X] T001 [P] Verify existing monorepo layout (`apps/api`, `apps/web`, `apps/mobile`, `packages/*`) matches the module boundaries in `docs/architecture/ARCHITECTURE.md` — confirmation only, no change expected (FR-001)
- [X] T002 Add `mypy` invocation and `ruff check` confirmation to local dev loop by verifying `apps/api/pyproject.toml` dev deps are installed with `pip install -e '.[dev]'` in `apps/api/` (no file change if already correct; fix if `mypy` config section is missing)
- [X] T003 [P] Add a `[tool.mypy]` section to `apps/api/pyproject.toml` (target Python 3.13, `strict = false` baseline acceptable for foundation scope)
- [X] T004 [P] Confirm `apps/web/package.json` has no runtime dependency misplaced in `devDependencies` or vice versa (move `@vitejs/plugin-react` to `devDependencies`)

**Checkpoint**: Toolchains run locally before any foundational code is added.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Infrastructure every user story depends on — config loading, logging, storage port,
DB session/migration scaffold. No user story can be verified end-to-end without this phase.

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [X] T005 Create `apps/api/src/agenith/config.py` with a `pydantic-settings` `Settings` class reading `AGENITH_ENV`, `DATABASE_URL`, `REDIS_URL`, `RUSTFS_ENDPOINT`, `RUSTFS_BUCKET`, `RUSTFS_ACCESS_KEY`, `RUSTFS_SECRET_KEY` as required fields (no defaults for secrets) per data-model.md's Environment Configuration table
- [X] T006 [P] Create `apps/api/src/agenith/logging.py` configuring `structlog` with a JSON renderer when `AGENITH_ENV != "development"` and a console renderer otherwise, per research.md's Structured Logging decision
- [X] T007 [P] Create `apps/api/src/agenith/storage/port.py` defining a `StoragePort` protocol/ABC with a `ping() -> bool` method, per Constitution VII/XIX and research.md's Storage Access decision
- [X] T008 Create `apps/api/src/agenith/storage/s3_adapter.py` implementing `StoragePort` via `boto3` against `RUSTFS_ENDPOINT`/`RUSTFS_BUCKET`, using `head_bucket` for `ping()` (depends on T005, T007)
- [X] T009 Create `apps/api/src/agenith/db/session.py` with a SQLAlchemy 2 engine/session factory built from `Settings.DATABASE_URL` (depends on T005)
- [X] T010 [P] Create `apps/api/alembic.ini` and `apps/api/migrations/env.py` wiring Alembic to the engine in T009, with an empty `apps/api/migrations/versions/` directory (no schema yet), per data-model.md's Migration Scaffolding section
- [X] T011 Wire `apps/api/src/agenith/main.py` to call the logging setup (T006) at startup and construct the `Settings` (T005) once at import/startup time, failing fast with a clear error if a required variable is missing (FR-010)

**Checkpoint**: Config, logging, storage port, DB session and migration scaffold all exist and
import cleanly — user story implementation can now begin.

---

## Phase 3: User Story 1 - Clone and start the stack locally (Priority: P1) 🎯 MVP

**Goal**: A contributor clones the repo, copies `.env.example` to `.env`, runs one Compose
command, and gets a running/healthy stack with a working, localized, themeable Web shell that
shows live API status — zero source edits.

**Independent Test**: Run quickstart.md sections 1–3 on a clean checkout.

### Tests for User Story 1

- [X] T012 [P] [US1] Extend `apps/api/tests/test_health.py`: assert `GET /health/live` returns 200 `{"status": "ok"}` even when DB/Redis/storage checks would fail (mock/patch the check functions to raise, confirm liveness is unaffected)
- [X] T013 [P] [US1] Extend `apps/api/tests/test_health.py`: assert `GET /health/ready` returns 200 with `checks.*` all `"ok"` when all dependencies succeed, and 503 with the specific failing key set to `"error"` when one dependency (parametrize: database, redis, storage) is mocked to fail
- [X] T014 [P] [US1] Create `apps/api/tests/test_storage_port.py`: assert `StoragePort.ping()` contract (returns `True`/`False`, never raises to the caller) against a fake/stub adapter, per plan.md's Testing Strategy (contract-level, not adapter-specific)
- [X] T015 [P] [US1] Create `apps/api/tests/test_migrations.py`: assert `alembic upgrade head` then `alembic downgrade base` run cleanly against a disposable test database URL

### Implementation for User Story 1

- [X] T016 [US1] Create `apps/api/src/agenith/health/checks.py` with `check_database()`, `check_redis()`, `check_storage()` functions (DB: `SELECT 1` via T009's session; Redis: `PING` via `redis-py`; Storage: `StoragePort.ping()` via T008), each returning ok/error without raising (depends on T008, T009)
- [X] T017 [US1] Create `apps/api/src/agenith/health/router.py` with `GET /health/live` (always 200, no dependency check, FR-002) and `GET /health/ready` (200 when all of T016's checks pass, 503 with `checks` map identifying the failing dependency otherwise, FR-003), per contracts/health-api.md (depends on T016)
- [X] T018 [US1] Wire the health router into `apps/api/src/agenith/main.py`, replacing the current placeholder `/health/live` and `/health/ready` handlers (depends on T017)
- [X] T019 [P] [US1] Create `apps/web/src/i18n/messages.ts` exporting typed `en-US`/`pt-BR` message maps, extracted from the current inline `messages` object in `apps/web/src/main.tsx`, adding an `apiUnavailable`/`apiOk` string pair (FR-005, research.md's Frontend i18n decision)
- [X] T020 [P] [US1] Create `apps/web/src/i18n/useLocale.ts` — a hook selecting `en-US`/`pt-BR` from `navigator.language` with a defined default fallback for any other locale (Edge Cases: unsupported browser locale)
- [X] T021 [P] [US1] Create `apps/web/src/theme/useTheme.ts` — a hook defaulting to `window.matchMedia('(prefers-color-scheme: dark)')` and exposing a manual light/dark override (FR-006), extracted from the current inline logic in `apps/web/src/main.tsx`
- [X] T022 [P] [US1] Create `apps/web/src/api/health.ts` — a `fetchLiveness()` function calling `GET /health/live` with a short timeout, resolving to `"ok" | "unavailable"`, never throwing to the caller (FR-004, contracts/health-api.md's consumer contract)
- [X] T023 [US1] Refactor `apps/web/src/main.tsx` to use T019/T020/T021/T022: render the API status via `fetchLiveness()` on mount, showing `apiOk`/`apiUnavailable` per T019's strings, and keep the shell rendering even when the fetch fails (Edge Cases: API unreachable) (depends on T019, T020, T021, T022)
- [X] T024 [US1] Add a Vite dev-server proxy (or equivalent same-origin routing) for `/health/live` in `apps/web/vite.config.ts` so the Web container can reach the API container by service name in Compose without hardcoding a cross-origin URL (depends on T022)
- [X] T025 [US1] Add an explicit `healthcheck` block for the `rustfs` service in `docker-compose.yml` (currently the only service without one) and add an `api` → `rustfs` `depends_on` entry alongside the existing `postgres`/`redis` dependencies (Edge Cases: startup ordering)

**Checkpoint**: User Story 1 fully functional — `make dev-up` yields a healthy stack; Web shell
shows live/localized/themeable status; readiness reflects real dependency health.

---

## Phase 4: User Story 2 - Run the same stack across environments without editing source (Priority: P2)

**Goal**: The same images/config run against dev/staging/homolog/prod through overlays and
per-environment `.env` files only, with isolated volumes and fail-fast on missing secrets.

**Independent Test**: Run quickstart.md sections 4–5.

### Tests for User Story 2

- [X] T026 [P] [US2] Create `apps/api/tests/test_config.py`: assert `Settings()` raises a clear validation error (not a silent default) when any required variable (`DATABASE_URL`, `REDIS_URL`, `RUSTFS_*`) is absent from the environment, per FR-010 (depends on T005)

### Implementation for User Story 2

- [X] T027 [P] [US2] Add `.env.staging.example`, `.env.homolog.example`, `.env.prod.example` at repo root, mirroring `.env.example` with environment-appropriate placeholder values and a comment noting these are examples, not real per-environment secrets (FR-011)
- [X] T028 [US2] Verify/adjust `docker-compose.staging.yml`, `docker-compose.homolog.yml`, `docker-compose.prod.yml` so none of them mount `apps/*` source (bind-mounts remain exclusive to `docker-compose.dev.yml`), per FR-008
- [X] T029 [US2] Add distinct named volumes per environment for `postgres_data`/`redis_data`/`rustfs_data` by parameterizing volume names via a `${AGENITH_ENV}` (or per-overlay explicit override) in the relevant overlay files, so staging/homolog/prod never share a volume name with development, per FR-009
- [X] T030 [US2] Update `docs/development/SPECKIT-WORKFLOW.md` or a new `docs/development/ENVIRONMENTS.md` documenting how to render/start each overlay with its own `--env-file`, cross-referencing `docs/architecture/DEPLOYMENT.md` (Constitution XX: docs evolve with the system)

**Checkpoint**: All four Compose renders differ only by overlay/env file; missing-secret startup
fails clearly; volumes are environment-isolated.

---

## Phase 5: User Story 3 - Trust automated checks before merging (Priority: P3)

**Goal**: CI automatically lints/tests the backend and type-checks/builds the Web app on every
pull request and reports pass/fail, with no branch-protection configuration in this feature's
scope (per the clarified FR-014).

**Independent Test**: Run quickstart.md section 6.

### Implementation for User Story 3

- [X] T031 [US3] Add a `mypy src` step to the `api` job in `.github/workflows/ci.yml`, after the existing `ruff check` step, using the `[tool.mypy]` config from T003
- [X] T032 [P] [US3] Add a `tsc --noEmit` (or rely on `npm run build`'s existing `tsc -b` step, confirming it fails the job on type errors) verification note/comment in `.github/workflows/ci.yml`'s `web` job — add the explicit step if `npm run build` does not already fail on type errors
- [X] T033 [US3] Add a `# TODO(005+): add web test runner and component-level test for health status fetch/render` comment in `.github/workflows/ci.yml`'s `web` job — no test runner exists in `apps/web/package.json` yet; introducing one is out of scope per plan.md's Testing Strategy

**Checkpoint**: A trivial PR shows both `api` and `web` CI jobs running and reporting status; a
deliberately broken change on a throwaway branch shows the same jobs failing.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: Documentation, security-of-configuration review, and final quickstart validation
across all three stories.

- [X] T034 [P] Update `.env.example` with any variable introduced by T005/T008 that is not already listed (cross-check against data-model.md's Environment Configuration table)
- [X] T035 [P] Grep `compose*.yml` for `:-` fallback syntax applied to `POSTGRES_PASSWORD`, `RUSTFS_ACCESS_KEY`, `RUSTFS_SECRET_KEY`, or `DATABASE_URL`; replace any match with the `:?set VAR` fail-fast pattern already used elsewhere (Constitution XI)
- [X] T036 [P] Update `docs/architecture/ARCHITECTURE.md` or add a short note confirming the `StoragePort` introduced in T007/T008 matches the architecture doc's `STORE[StoragePort]` node — no diagram change expected, just confirm consistency (Constitution XX)
- [X] T037 Run `quickstart.md` end-to-end (all 6 sections) on a clean checkout and record results in the PR description
- [X] T038 Update `specs/SPEC-BACKLOG.md` status marker (if the project convention tracks completed specs) or confirm no update is needed — confirmed: SPEC-BACKLOG.md has no status-marker convention, no update needed

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories.
- **US1 (Phase 3)**: Depends on Foundational. No dependency on US2/US3.
- **US2 (Phase 4)**: Depends on Foundational. Independent of US1 (touches Compose/docs, not API/Web code), but sequencing after US1 is recommended since US1 proves the dev overlay works first.
- **US3 (Phase 5)**: Depends on Foundational + benefits from US1's code existing (lint/type-check targets), but the CI wiring itself has no code dependency on US1/US2 output.
- **Polish (Phase 6)**: Depends on US1 + US2 + US3 all complete.

### Parallel Opportunities

- T001, T003, T004 in parallel (different files/checks).
- T006, T007 in parallel (different files); T008 depends on T005+T007.
- T010 in parallel with T009 (different files; both feed T011 wiring only at startup, not each other).
- T012–T015 (all test files) in parallel with each other, but all depend on T016–T018 existing to actually pass — write first per Testing Strategy, expect red until implementation lands.
- T019, T020, T021, T022 in parallel (four independent new files); T023 depends on all four.
- T027 in parallel with T028/T029 (different files).
- T031, T032 in parallel (same file, different job blocks — coordinate to avoid merge conflict if run by different people).

---

## Coverage Check (against explicit review points)

| Review point | Tasks |
|---|---|
| API shell/health | T001, T011, T016, T017, T018, T012, T013 |
| Web shell/i18n/theme | T019, T020, T021, T023 |
| PostgreSQL/Redis/RustFS | T007, T008, T009, T016, T025 |
| Compose e overlays | T025, T028, T029 |
| env/documentação | T027, T030, T034 |
| lint/test/build CI | T002, T031, T032, T033 |
| healthchecks | T017, T025 |
| segurança mínima de configuração | T005, T011, T026, T035 |
| atualização documental | T030, T036, T038 |

All nine points have at least one task. No gap.

---

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 (Setup) → Phase 2 (Foundational) → Phase 3 (US1).
2. **STOP and VALIDATE**: run quickstart.md sections 1–3 independently.
3. This alone satisfies SC-001 and SC-005 — a demoable local foundation.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → validate → demo (MVP).
3. US2 → validate (SC-002) → demo.
4. US3 → validate (SC-003) → demo.
5. Polish → final quickstart pass, docs updated.
