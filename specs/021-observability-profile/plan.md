# Implementation Plan: Observability Profile

**Branch**: `021-observability-profile` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/021-observability-profile/spec.md`

## Summary

Extends 001's existing cross-cutting infrastructure — `logging.py` (structlog), `health/router.py`
(`/health/live`, `/health/ready`), `config.py` (`Settings`), and the base `docker-compose.yml` — with
request/correlation-ID propagation, a metrics endpoint, OpenTelemetry instrumentation hooks, and a
new optional `observability` Docker Compose profile (OpenTelemetry Collector, Prometheus, Grafana,
Loki+Tempo). No new domain module — this is infrastructure/operational work, not a business-logic
feature, matching `ARCHITECTURE.md`'s existing framing of the "optional observability stack" as a
system component alongside `postgres`/`redis`/`rustfs`, not a module under
`apps/api/src/agenith/*/`.

## Technical Context

**Language/Version**: Python 3.13 (backend) — unchanged. No frontend work (dashboards are Grafana
config, not `apps/web` code).

**Primary Dependencies**: `structlog` (already present, 001) for correlation-ID-bound logging;
`opentelemetry-sdk` + `opentelemetry-instrumentation-fastapi` + `opentelemetry-exporter-otlp` (new —
industry-standard instrumentation, named explicitly by PRD §26/OBSERVABILITY.md as "OpenTelemetry
Collector," requiring an OTel-emitting SDK on the API/worker side to have anything to collect);
`prometheus-client` or the OTel Prometheus exporter (new — for the metrics endpoint, FR-003).

**Storage**: No new PostgreSQL tables — this feature produces telemetry (logs/metrics/traces), not
persisted application data. No Redis usage beyond what already exists.

**Testing**: pytest + FastAPI TestClient (backend) — asserting correlation-ID presence in captured
log output, metrics-endpoint response shape, and sensitive-value absence via a log/metric/trace
capture fixture (no live Prometheus/Grafana/OTel Collector required for these tests — mirrors
010/011/016/017's no-live-vendor-call precedent, applied here to no-live-observability-backend).

**Target Platform**: Linux server (Docker Compose) — this feature is Compose-profile and
backend-instrumentation work, no browser-facing component.

**Project Type**: Infrastructure/cross-cutting feature — no new domain module, extends existing
001 infrastructure files plus a new `docs/architecture/OBSERVABILITY.md`-referenced Compose profile.

**Performance Goals**: Instrumentation overhead MUST be negligible on the request path — this
feature does not introduce a new measurable performance target beyond "does not meaningfully slow
requests," consistent with correlation-ID/structured-logging already being present in 001 without a
stated performance budget.

**Constraints**: FR-006/FR-011 require the core system's health/function be completely independent
of the `observability` profile's state — this shapes both the Compose profile boundary (Prometheus/
Grafana/OTel Collector/Loki/Tempo are `profiles: ["observability"]` services, never in `depends_on`
for `api`/`worker`/`web`) and the instrumentation approach (OTel SDK exports are configured to a
collector endpoint that, if unreachable, must fail silently/asynchronously — never block or fail a
request). FR-009 requires zero raw secrets/tokens/full-auth-headers/unnecessary-content in any
telemetry — this shapes what the instrumentation captures (request path/method/status/duration/
correlation-ID; never headers/bodies wholesale).

**Scale/Scope**: Extends 001's existing files (`logging.py`, `config.py`, `health/`, `docker-compose.yml`)
plus adds a new `apps/api/src/agenith/observability/` support module (middleware for correlation-ID
propagation, metrics-endpoint route, OTel setup) — this is the one new lightweight module this
feature introduces, but it is infrastructure/middleware, not a business-domain module, so it does
not require an `ARCHITECTURE.md` module-list change (mirrors how `health/` itself was never listed
as a business module).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | N/A | No new product/architecture decision required — OBSERVABILITY.md/PRD §26 already authoritative |
| III | Human-in-the-loop is a domain primitive | N/A | Not applicable — this feature produces telemetry, not actions requiring approval |
| IV | Tenant and project isolation | Pass | FR-009 ensures telemetry never leaks cross-tenant Project content |
| V | API-first architecture | N/A | No new user-facing API contract — metrics endpoint is an operational endpoint, not a product API |
| VI | Modular monolith before microservices | Pass | New `observability/` support module stays within the monolith, no new service beyond the already-planned optional Compose profile |
| VII | Domain rules do not depend on vendors | Pass | OTel SDK/exporter usage is confined to `observability/` middleware/setup code, never imported by domain logic in other modules |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | FR-008 only correlates existing AgentRun IDs into telemetry, does not change agent/skill governance |
| X | Data changes are migration-first | N/A | No new persisted tables |
| XI | Security by default | Pass | FR-009 is a direct implementation of Constitution XI applied to telemetry |
| XII | Auditability and traceability | Pass | This entire feature exists to deepen auditability/traceability (FR-002, FR-008, FR-010) |
| XIII | i18n from first UI implementation | N/A | No UI in this feature (Grafana dashboards are operator tooling, not end-user product UI) |
| XIV | Accessible light/dark UI | N/A | No product UI in this feature |
| XV | Docker-first self-hosting | Pass | FR-005's Compose profile is the direct implementation of this principle applied to observability |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | No existing contract changes — new metrics endpoint and correlation-ID header are additive |
| XVIII | Source-of-truth is explicit | N/A | Telemetry is not a source of truth for application state |
| XIX | Storage is S3-compatible by contract | N/A | Not touched |
| XX | Documentation evolves with the system | Pass | FR-012 requires extending `docs/architecture/OBSERVABILITY.md` |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/021-observability-profile/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/observability/     # NEW support module (infrastructure, not a domain module)
├── correlation.py       # request-ID middleware, binds to structlog contextvars (FR-002)
├── metrics.py            # metrics endpoint route + OTel/Prometheus instrumentation wiring (FR-003, FR-004)
├── otel_setup.py          # OpenTelemetry SDK/exporter configuration, no-op-safe when collector absent (FR-004, FR-006)
└── redaction.py           # shared helpers ensuring sensitive fields never enter telemetry (FR-009)

apps/api/src/agenith/logging.py          # EXTENDED: bind correlation ID into shared_processors (FR-001, FR-002, existing file, minimal change)
apps/api/src/agenith/config.py           # EXTENDED: OTEL_EXPORTER_ENDPOINT (optional, defaults unset) (FR-004)
apps/api/src/agenith/health/router.py    # UNCHANGED — existing /health/live, /health/ready remain as-is

apps/api/tests/observability/
└── (correlation-ID, metrics-endpoint, redaction, cross-boundary-propagation tests)

docker-compose.yml                              # EXTENDED: api/worker gain OTEL_EXPORTER_ENDPOINT env var (optional)
docker-compose.observability.yml                # NEW: otel-collector, prometheus, grafana, loki, tempo services, `profiles: ["observability"]`

infra/observability/                      # NEW: Grafana dashboard-as-code (JSON provisioning), Prometheus scrape config, OTel Collector config
├── grafana/dashboards/{api,worker,infra}.json
├── grafana/provisioning/
├── prometheus.yml
└── otel-collector-config.yml

docs/architecture/OBSERVABILITY.md        # EXTENDED: operational setup instructions (FR-012)
```

**Structure Decision**: A new lightweight `observability/` support module under
`apps/api/src/agenith/` (middleware/instrumentation only, no domain entities, no repository) plus a
separate `docker-compose.observability.yml` overlay file (keeping the base `docker-compose.yml` unmodified in
spirit — only adding optional env vars — consistent with FR-006/FR-011's independence requirement).
`infra/observability/` holds dashboard-as-code and collector/scrape configuration, mirroring the
existing top-level `infra/` directory's role for infrastructure-as-code (separate from application
source).

## Testing Strategy

Per Constitution IV/XI/XII and FR-002/FR-006/FR-008/FR-009/FR-010/FR-011, tests are required.
Minimum scenarios beyond standard positive-path checks:

1. **Core stack independence**: representative health/functional test suite passes identically
   whether `OTEL_EXPORTER_ENDPOINT` is set (simulating profile-enabled) or unset (FR-006, FR-011,
   SC-001).
2. **Correlation ID present and propagated**: an API request without an incoming correlation header
   generates one; a request with an incoming header (simulating a caller or an API→worker hop)
   propagates it unchanged into every log line for that request (FR-002, FR-010, SC-005).
3. **Metrics endpoint always available**: the metrics endpoint returns a valid response regardless
   of whether any OTel Collector/Prometheus is reachable (FR-003, SC-001).
4. **Collector-unreachable does not block requests**: with `OTEL_EXPORTER_ENDPOINT` pointed at an
   unreachable address, a normal API request still completes successfully within a normal time
   bound (FR-006, FR-011, Edge Cases).
5. **No sensitive data in telemetry**: representative flows touching a stored AI credential (010), a
   session cookie/auth header (002), and Project content (006) produce captured log/metric/trace
   output containing no raw secret/token/header/content value (FR-009, SC-003).
6. **AgentRun/integration correlation**: a simulated AgentRun (012) execution and a simulated
   external integration call (016) each produce telemetry containing their respective execution
   identifier (FR-008, SC-004).
7. **Dashboard provisioning present**: the `observability` Compose profile's Grafana service starts
   with the API/worker/infra dashboard files already provisioned (not manually added), verified by
   a file-presence/provisioning-config check (FR-007).

## Complexity Tracking

*No violations — table omitted.*
