# Observability

## Core always enabled

- structured JSON logs in non-dev environments;
- request/correlation IDs;
- `/health/live` and `/health/ready`;
- metrics endpoint;
- AgentRun/external integration execution IDs;
- audit trail.

All of the above run identically whether the optional `observability` Compose profile is enabled,
disabled, or enabled-but-unreachable (feature 021, FR-006/FR-011) — none of this depends on
anything actually consuming it. OpenTelemetry instrumentation on the API and worker is itself part
of "core" too: spans/metrics are always produced internally; only the OTLP *export* is optional
(gated by `OTEL_EXPORTER_ENDPOINT` being set).

### Correlation IDs

Every request gets a correlation ID (`X-Request-ID` header — adopted if the caller supplies one,
generated otherwise), bound into `structlog`'s context for the duration of the request and echoed
back in the response header. It propagates:
- **API → AgentRun (012) / external integration (016)**: the run/call's own execution ID
  (`run_id` / `integration_call_id`) is bound additively alongside the request ID, appearing in
  every log line and span produced during that run/call — this is how a specific AgentRun or
  GitHub call is correlated with system telemetry.
- **API → worker**: when a job is enqueued, `agenith.observability.correlation.with_job_correlation`
  attaches the originating request's correlation ID to the job payload; the worker binds it back
  via `bind_job_correlation` for the duration of processing.
- **Non-request-work (scheduled/periodic jobs)**: `new_correlation_id()` generates a fresh ID —
  every unit of work has exactly one correlation identifier, inherited or self-generated.

### Metrics endpoint

`GET /metrics` (Prometheus exposition format) is always mounted — request counts and latency
histograms, labeled by route template/method/status-class only (never a raw ID or content value).

## Optional Compose profile `observability`

```
docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up
```

Brings up:
- **OpenTelemetry Collector** — receives OTLP traces/logs from the API/worker (`OTEL_EXPORTER_ENDPOINT`
  must be set on `api`/`worker`, e.g. `http://otel-collector:4317`, to actually export to it);
- **Prometheus** — scrapes the API's `/metrics`, plus `postgres-exporter`/`redis-exporter`;
- **Grafana** — pre-provisioned with dashboards for API, worker, and infra
  (`infra/observability/grafana/dashboards/*.json`, auto-loaded, no manual import step) and
  datasources for Prometheus/Loki/Tempo;
- **Loki** — log storage, fed by the Collector's logs pipeline;
- **Tempo** — trace storage, fed by the Collector's traces pipeline (Loki+Tempo is the default
  pairing for "Loki and/or Tempo" — both, swappable by an operator editing
  `docker-compose.observability.yml`/`infra/observability/*.yml` directly; no application code depends on
  which trace backend is configured).

Agenith must remain functional when this profile is disabled — and remains functional even if
enabled and its services later become unreachable (the OTLP exporter's background export thread
never blocks a request; an unreachable Collector just means nothing gets exported, silently).

RustFS has no bundled Prometheus exporter in this profile — monitor it via its own console
(`http://localhost:9001`) or via `/health/ready`'s `storage` check.

## Sensitive data

Do not put provider API keys, reset tokens, passwords, full auth headers or unnecessary project
content in telemetry. This is enforced structurally, not just by convention
(`agenith.observability.redaction`):
- every structured log line passes through `redact_log_event` (wired into `logging.py`'s
  processor chain) before it is ever written;
- every span passes through `RedactingSpanProcessor` before it reaches the real OTLP exporter;
- entity IDs (an Idea's, Task's, or credential's ID) ARE permitted — entity body/content fields
  (an Idea's text, a Task's description, a comment's body, a credential's value) are NOT;
- AgentRun/integration execution IDs are the deliberate exception — they are correlation keys, not
  secrets, and are never redacted;
- code that touches credentials/tokens/content must sanitize any exception message before logging
  it (`agenith.observability.redaction.sanitize_exception_message`), rather than logging the raw
  exception text, which could contain an interpolated secret.
