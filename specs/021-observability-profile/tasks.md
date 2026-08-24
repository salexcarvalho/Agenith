# Tasks: Observability Profile

**Input**: Design documents from `/specs/021-observability-profile/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/observability-contracts.md](contracts/observability-contracts.md)

**Tests**: Included — plan.md's Testing Strategy requires 7 scenarios (core independence across all
3 profile states, correlation-ID presence/propagation, metrics-endpoint always-available,
collector-unreachable non-blocking, no-sensitive-data, AgentRun/integration correlation, dashboard
provisioning). Not optional.

**Organization**: Tasks grouped by user story (US1–US3, per spec.md priorities, all P1).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3, or blank for Setup/Foundational/Polish

## Path Conventions

New `apps/api/src/agenith/observability/` support module; extends `logging.py`, `config.py`;
new `docker-compose.observability.yml`; new `infra/observability/`. Tests in
`apps/api/tests/observability/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: New directories and files scaffolding.

- [x] T001 [P] Create `apps/api/src/agenith/observability/` with empty `{correlation.py,metrics.py,otel_setup.py,redaction.py}`.
- [x] T002 [P] Create `apps/api/tests/observability/` test directory scaffold.
- [x] T003 [P] Create `infra/observability/{grafana/dashboards,grafana/provisioning}/` directory scaffolds.
- [x] T004 [P] Add OpenTelemetry/Prometheus client dependencies to `apps/api/pyproject.toml` (research.md Decision 1, Decision 2, Decision 6).

**Checkpoint**: Directory structure and dependencies in place.

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Correlation-ID middleware and OTel instrumentation setup every user story depends on.

**⚠️ CRITICAL**: Blocks all of Phase 3–5.

- [x] T005 Implement `apps/api/src/agenith/observability/correlation.py` — request-ID middleware, binds into `structlog.contextvars` (FR-002, research.md Decision 3, depends on T001).
- [x] T006 Extend `apps/api/src/agenith/logging.py` to ensure correlation ID flows through `shared_processors` unchanged (FR-001, minimal-change per research.md Decision 3, depends on T005).
- [x] T007 Implement `apps/api/src/agenith/observability/redaction.py` — shared redaction helpers for credentials/tokens/auth-headers/content/exception-messages (FR-009, depends on T001).
- [x] T008 Implement `apps/api/src/agenith/observability/otel_setup.py` — OTel SDK/exporter configuration, no-op-safe when `OTEL_EXPORTER_ENDPOINT` unset or unreachable (FR-004, FR-006, FR-011, depends on T001, T004).
- [x] T009 Implement `apps/api/src/agenith/observability/metrics.py` — `/metrics` route in Prometheus exposition format, always mounted (FR-003, depends on T001, T004).
- [x] T010 Extend `apps/api/src/agenith/config.py` with optional `OTEL_EXPORTER_ENDPOINT` setting (depends on T008).
- [x] T011 Wire `correlation.py` middleware and `metrics.py` route into the FastAPI app factory (depends on T005, T009).

### Foundational tests

- [x] T012 [P] Test: correlation ID generated when absent, adopted when present via `X-Request-ID`, echoed in response header (FR-002, contracts/observability-contracts.md) — `apps/api/tests/observability/test_correlation.py`.
- [x] T013 [P] Test: `/metrics` returns 200 with Prometheus-format output with no OTel Collector reachable (FR-003, SC-001) — `apps/api/tests/observability/test_metrics_endpoint.py`.
- [x] T014 [P] Test: `OTEL_EXPORTER_ENDPOINT` pointed at an unreachable address does not block or fail a normal request (FR-006, FR-011, CHK001) — `apps/api/tests/observability/test_collector_unreachable.py`.

**Checkpoint**: Foundation ready — correlation ID and metrics endpoint testable in isolation, user
story implementation can begin.

---

## Phase 3: User Story 1 - Operator runs Agenith with zero observability profile enabled (Priority: P1) 🎯 MVP

**Goal**: Prove core independence from the optional profile (FR-001–FR-003, FR-006, FR-011).

**Independent Test**: Start base Compose stack without `observability` profile; confirm logs,
health, and metrics endpoint all function.

### Tests for User Story 1 ⚠️

- [x] T015 [P] [US1] Test: core services start/reach healthy state without the profile, matching current (pre-feature) behavior exactly (FR-006 condition 1, SC-001) — `apps/api/tests/observability/test_core_independence.py`.
- [x] T016 [P] [US1] Test: structured JSON log line for a request contains a correlation ID with zero external listener present (FR-001, FR-002) — `apps/api/tests/observability/test_correlation.py` (extends T012).
- [x] T017 [P] [US1] Test: `/metrics` functions with zero external scraper present (User Story 1 scenario 3) — `apps/api/tests/observability/test_metrics_endpoint.py` (extends T013).

### Implementation for User Story 1

- [x] T018 [US1] Verify/adjust `apps/api/src/agenith/health/router.py` is unaffected by the new observability module (no import coupling) (FR-006, depends on T011).
- [x] T019 [US1] Document core-vs-optional split in `docs/architecture/OBSERVABILITY.md` (FR-012, depends on T011).

**Checkpoint**: Core independence proven and testable — MVP deliverable.

---

## Phase 4: User Story 2 - Operator enables the observability profile for metrics, tracing and dashboards (Priority: P1)

**Goal**: The optional Compose profile, dashboards, and AgentRun/integration correlation
(FR-004, FR-005, FR-007, FR-008).

**Independent Test**: Enable `observability` profile; confirm Prometheus scrapes, Grafana
dashboards render, traces/logs correlate.

### Tests for User Story 2 ⚠️

- [x] T020 [P] [US2] Test: OTel instrumentation on API produces spans/metrics consumable by an OTLP receiver (mocked collector) (FR-004) — `apps/api/tests/observability/test_otel_instrumentation.py`.
- [x] T021 [P] [US2] Test: a simulated 012 AgentRun execution produces telemetry containing its execution ID (FR-008, SC-004) — `apps/api/tests/observability/test_agentrun_correlation.py`.
- [x] T022 [P] [US2] Test: a simulated 016 external integration call produces telemetry containing its execution ID (FR-008, SC-004) — `apps/api/tests/observability/test_integration_correlation.py`.
- [x] T023 [P] [US2] Test: Grafana provisioning config references all required dashboard files (API/worker/infra) present on disk (FR-007) — `apps/api/tests/observability/test_dashboard_provisioning.py`.

### Implementation for User Story 2

- [x] T024 [US2] Create `docker-compose.observability.yml` with `otel-collector`, `prometheus`, `grafana`, `loki`, `tempo` services, `profiles: ["observability"]` (FR-005, research.md Decision 4, depends on T008).
- [x] T025 [US2] Add `OTEL_EXPORTER_ENDPOINT` env var to `api`/`worker` service definitions in `docker-compose.yml` (optional, unset by default) (depends on T010).
- [x] T026 [US2] Author `infra/observability/prometheus.yml` scrape config targeting the API's `/metrics` (depends on T009).
- [x] T027 [US2] Author `infra/observability/otel-collector-config.yml` (depends on T024).
- [x] T028 [US2] Author `infra/observability/grafana/dashboards/{api,worker,infra}.json` dashboard-as-code (FR-007, research.md Decision 5, depends on T003).
- [x] T029 [US2] Author `infra/observability/grafana/provisioning/` config to auto-load T028's dashboards on Grafana start (depends on T028).
- [x] T030 [US2] Instrument AgentRun execution (012's design) to include its execution ID in span/log attributes via `otel_setup.py`/`correlation.py` helpers (FR-008, depends on T008, T005).
- [x] T031 [US2] Instrument external integration calls (016's design) to include their execution ID in span/log attributes (FR-008, depends on T008, T005).

**Checkpoint**: Optional profile fully functional and testable, layered on Phase 3's independence
guarantee.

---

## Phase 5: User Story 3 - No sensitive data is exported to telemetry (Priority: P1)

**Goal**: Redaction correctness across credentials, tokens, headers, content, and exceptions
(FR-009, FR-010).

**Independent Test**: Trigger flows touching credentials/tokens/content; inspect telemetry for
leakage.

### Tests for User Story 3 ⚠️

- [x] T032 [P] [US3] Test: a flow touching a stored 010 AI credential produces telemetry with no raw credential value, only an ID reference (FR-009, SC-003) — `apps/api/tests/observability/test_redaction_credentials.py`.
- [x] T033 [P] [US3] Test: a flow with an active session/auth header produces telemetry with no full token/header value (FR-009, SC-003) — `apps/api/tests/observability/test_redaction_auth.py`.
- [x] T034 [P] [US3] Test: a flow touching a 006 Idea's body content produces telemetry with only the entity ID, not the body (FR-009, CHK003) — `apps/api/tests/observability/test_redaction_content.py`.
- [x] T035 [P] [US3] Test: an exception raised while handling credential/token/content data produces a sanitized log entry, not a raw exception message (FR-009, CHK004) — `apps/api/tests/observability/test_redaction_exceptions.py`.
- [x] T036 [P] [US3] Test: a non-request-originated job (simulated periodic/scheduled work) generates its own fresh correlation ID (FR-010, CHK005) — `apps/api/tests/observability/test_correlation_background_job.py`.
- [x] T037 [P] [US3] Test: correlation ID propagates unchanged from API to worker via job payload (FR-010, SC-005) — `apps/api/tests/observability/test_correlation_propagation.py`.

### Implementation for User Story 3

- [x] T038 [US3] Implement credential/token/auth-header redaction rules in `redaction.py`, wired into `otel_setup.py`'s span-attribute processor and `correlation.py`'s log processor (FR-009, depends on T007, T008).
- [x] T039 [US3] Implement Project-content redaction rules (entity-ID-only, no body fields) in `redaction.py` (FR-009, depends on T007).
- [x] T040 [US3] Implement exception-message sanitization wrapper used by modules touching sensitive data (FR-009, depends on T007).
- [x] T041 [US3] Implement fresh-correlation-ID generation for non-request-originated (worker-scheduled) job entry points (FR-010, depends on T005).
- [x] T042 [US3] Implement correlation-ID propagation into worker job payloads at the API's job-enqueue call sites (FR-010, depends on T005).

**Checkpoint**: Redaction and correlation-propagation guarantees independently verified.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [x] T043 [P] Extend `docs/architecture/OBSERVABILITY.md` with operational setup instructions (enabling the profile, what each component does) (FR-012).
- [x] T044 [P] Extend README/operator docs with the Compose profile activation command (contracts/observability-contracts.md).
- [x] T045 Full quickstart.md validation run (all 4 scenarios) against a local Compose stack, profile enabled and disabled.
      — 2026-08-23: cenários 1 e 3 automatizados em `scripts/validate/check_021_observability.py`
      (18 passed) e 2 e 4 em `scripts/validate/drill_021_observability.py` (15 passed). A execução
      encontrou três defeitos reais — vazamento de e-mail no log de acesso do uvicorn, o profile
      não subindo por drift de `:latest` em Tempo e OTel Collector, e o comando do quickstart
      derrubando a stack de dev. Todos corrigidos; evidência em `drill-evidence-2026-08-23.md`.

**Checkpoint**: Feature preparation complete — ready for `/speckit-analyze`.

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 (blocking) → Phase 3 (US1, MVP) → Phase 4 (US2, depends on Phase 3's core
  independence being verified first) → Phase 5 (US3, depends on Phase 2's `otel_setup.py`/
  `correlation.py` and Phase 4's instrumentation existing to redact) → Phase 6 (Polish).
- US1 must land before US2/US3 are meaningful to verify (independence is the precondition both
  other stories build on top of).

## Parallel Execution Examples

- Within Phase 2: T005, T007, T008, T009 (different files) largely parallel once T001/T004 done;
  T012-T014 (tests) in parallel.
- Within Phase 4: T026-T029 (config/dashboard files) in parallel; T020-T023 (tests) in parallel.
- Within Phase 5: T032-T037 (all test files) in parallel.

## Suggested MVP Scope

User Story 1 (Phase 3) alone satisfies the backlog's defining constraint ("without making it
mandatory for basic self-hosting") and is independently valuable/testable. User Story 1 + User
Story 3 (Phases 3, 5) together deliver a safe baseline (core independence + no sensitive-data
leakage) before the optional visualization stack (User Story 2, Phase 4) is added — Story 3 should
not be deferred past initial release given Constitution XI's security-by-default requirement.
