# Observability

## Core always enabled

- structured JSON logs in non-dev environments;
- request/correlation IDs;
- `/health/live` and `/health/ready`;
- metrics endpoint;
- AgentRun/external integration execution IDs;
- audit trail.

## Optional Compose profile `observability`

Planned components:
- OpenTelemetry Collector;
- Prometheus;
- Grafana;
- Loki and/or Tempo.

Agenith must remain functional when this profile is disabled.

## Sensitive data

Do not put provider API keys, reset tokens, passwords, full auth headers or unnecessary project content in telemetry.
