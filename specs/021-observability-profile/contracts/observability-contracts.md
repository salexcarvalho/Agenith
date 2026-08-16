# Contracts: Observability Profile

These are operational/infrastructure contracts, not product API endpoints (Constitution V's
API-first principle applies to product-facing contracts; this feature's surfaces are operator-
facing, consistent with plan.md's Constitution Check marking Principle V as N/A for this feature).

## GET /metrics

Always available, regardless of `observability` Compose profile state (FR-003, User Story 1
scenario 3).

**200** Prometheus exposition format (research.md Decision 2) — request counts, latency histograms,
basic process metrics, labeled by route/method/status-class. This contract does not mandate an
application-level authentication mechanism for the endpoint; access restriction (typically
network-level — not publicly exposed) is left to implementation-time infra hardening, consistent
with Prometheus's own common deployment pattern, since the endpoint carries no sensitive per-user
data by construction (FR-009).

## Correlation ID header contract

**Request header (optional, incoming)**: `X-Request-ID` — if present, its value is adopted as the
request's correlation ID and propagated (FR-002, FR-010). If absent, one is generated.

**Response header (always, outgoing)**: `X-Request-ID` — the resolved correlation ID (whether
adopted from the request or generated) is always echoed back, allowing a caller to correlate its own
logs with the server's.

**Propagation to worker**: when the API enqueues a job for asynchronous worker processing, the
job payload MUST include the originating request's correlation ID as a field, and the worker MUST
bind it into its own `structlog` context for the duration of that job (FR-010).

**Propagation to external integrations**: when the API makes an external call (e.g., 016's GitHub
integration), the correlation ID SHOULD be included in an outgoing header where the external
service's API supports custom headers/trace-context propagation, and MUST at minimum be present in
the API's own log lines surrounding that call (FR-010) — this feature does not require the external
vendor to honor or echo the header, only that Agenith's own telemetry captures the linkage.

## Compose profile activation contract

**Command**: `docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up`
(research.md Decision 4).

**Environment**: `OTEL_EXPORTER_ENDPOINT` (optional, unset by default on `api`/`worker`) — when set,
instrumentation exports to the given OTLP endpoint (normally the profile's own OTel Collector
service); when unset, instrumentation remains active (spans/metrics are still generated internally,
per plan.md's Scale/Scope note) but exports are simply not attempted, never blocking (FR-006,
FR-011).

**Grafana dashboards**: pre-provisioned from `infra/observability/grafana/dashboards/*.json` on
container start — no manual import step (FR-007, research.md Decision 5).
