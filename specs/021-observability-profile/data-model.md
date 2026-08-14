# Data Model: Observability Profile

## No new persisted entities

This feature produces telemetry (logs, metrics, traces), not stored application data — no new
PostgreSQL table, no Alembic migration. This mirrors 018/019's "no new backend entities" framing,
for a different reason: those features consumed existing contracts; this feature emits ephemeral
operational signal, and OBSERVABILITY.md/Constitution XVIII already establish that telemetry is
never a source of truth for application state.

## Conceptual (non-persisted) shapes

### CorrelationContext

Not a database row — a request-scoped value carried via `structlog.contextvars` and, where
OpenTelemetry is active, W3C trace-context headers.

| Field | Type | Notes |
|---|---|---|
| correlation_id | string (UUID or caller-supplied) | Generated if absent from an incoming request header; propagated unchanged across API→worker/API→external-integration boundaries (FR-002, FR-010). |
| trace_id / span_id | OTel-native identifiers | Present only when OpenTelemetry instrumentation is active (FR-004); independent of whether the optional Collector/Prometheus/Grafana profile is running — instrumentation itself is core, per plan.md's Scale/Scope note. |

### MetricsEndpoint response

Not a database row — an HTTP response in Prometheus exposition format (research.md Decision 2).

| Field | Type | Notes |
|---|---|---|
| metric_name | string | e.g., request counts, latency histograms, per-route. |
| labels | key-value pairs | MUST NOT include raw sensitive values (FR-009) — labels are limited to route/method/status-class/tenant-agnostic dimensions, never a raw credential, token, or Project-content value. |
| value | numeric | Counter/gauge/histogram value. |

### TelemetryRedactionRule (conceptual, implemented as code in `redaction.py`, not a data table)

| Concern | Rule |
|---|---|
| Credentials (010) | Never included; at most a credential ID reference (FR-009). |
| Session/auth tokens (002) | Never included, not even truncated — full auth header values are explicitly listed as prohibited by OBSERVABILITY.md. |
| Project content (006/007/009) | Entity IDs are fine; full text/body content is not included in telemetry (FR-009). |
| AgentRun/integration execution IDs (012/016) | Explicitly the OPPOSITE of redacted — these identifiers MUST appear in telemetry, since they are non-sensitive correlation keys, not secrets (FR-008). |

## Relationships

```text
Request ──carries──> CorrelationContext ──propagates across──> [API, Worker, External Integration Call]
Request ──produces──> log lines (structlog) + metrics (MetricsEndpoint) + traces (OTel, if active)
AgentRun/IntegrationCall ──carries execution ID──> included in telemetry (never redacted)
Credential/Token/ProjectContent ──never appears in──> any telemetry output (redaction.py enforced)
```

No new domain entities, no new repository, no new migration — this feature's "data model" is a
set of conceptual shapes enforced by middleware/instrumentation code, not persisted state.
