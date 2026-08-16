# Quickstart: Observability Profile

## Prerequisites

- 001's base Compose stack functional (already the case). No live Prometheus/Grafana/OTel Collector
  required for backend test isolation — a capture fixture for logs/metrics/traces suffices.

## Validation Scenario 1 — Core stack independence (User Story 1)

1. Run `docker compose up` (no `observability` profile, `OTEL_EXPORTER_ENDPOINT` unset).
2. Confirm `api`, `worker`, `web` reach healthy state exactly as today.
3. `GET /health/live`, `GET /health/ready` — expect unchanged behavior (001).
4. `GET /metrics` — expect a 200 with Prometheus-format output, no external scraper needed.
5. Make any authenticated API request — inspect the structured JSON log line — expect a
   correlation/request ID present (FR-002).

## Validation Scenario 2 — Enabling the profile (User Story 2)

1. Run `docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up`.
2. Confirm `otel-collector`, `prometheus`, `grafana`, `loki`, `tempo` start and reach healthy state,
   with zero changes made to `apps/api` or `apps/web` source code (FR-005, SC-002).
3. Open Grafana — expect API/worker/infra dashboards already present (FR-007).
4. Confirm Prometheus's target list shows the API's `/metrics` endpoint as `up`.
5. Trigger a 012 AgentRun (simulated/test) — expect its execution ID to be discoverable in the
   resulting trace/log data via Grafana (FR-008).

## Validation Scenario 3 — Sensitive data absence (User Story 3)

1. Trigger a flow exercising a stored 010 AI provider credential — inspect all resulting log/metric/
   trace output — expect no raw credential value present (FR-009).
2. Trigger a flow with an active session — inspect output — expect no full auth header/token value
   present.
3. Trigger a flow touching a 006 Idea's full text content — inspect output — expect only the
   Idea's ID present, not its body content.

## Validation Scenario 4 — Failure isolation (Edge Cases)

1. With the `observability` profile enabled, stop the `otel-collector`/`prometheus`/`grafana`
   services (simulating profile-service failure) while leaving `api`/`worker`/`web` running.
2. Confirm `api`/`worker`/`web` remain healthy and continue serving requests normally (FR-006,
   FR-011).

## Expected Outcome

All scenarios pass with zero core-functionality difference based on profile state, zero source-code
changes needed to toggle the profile, zero sensitive-value leakage into telemetry, and full
AgentRun/integration-call correlation available when the profile is enabled.
