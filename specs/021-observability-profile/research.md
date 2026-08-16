# Research: Observability Profile

## Decision 1: OpenTelemetry SDK for instrumentation, not a bespoke metrics/tracing layer

**Decision**: Use `opentelemetry-sdk` + `opentelemetry-instrumentation-fastapi` +
`opentelemetry-exporter-otlp` for API/worker instrumentation, exporting via OTLP to the optional
Collector.

**Rationale**: PRD §26 and OBSERVABILITY.md both explicitly name "OpenTelemetry Collector" as the
optional profile's ingestion point — an OTLP-emitting SDK on the application side is the only way to
produce data that Collector can meaningfully receive. This is industry-standard, vendor-neutral
instrumentation (matches Constitution VII's "domain rules do not depend on vendors" spirit, applied
here to observability tooling specifically).

**Alternatives considered**:
- *Vendor-specific SDK (e.g., a Datadog or New Relic agent)*: rejected — PRD names OpenTelemetry
  explicitly, and a vendor SDK would contradict the "optional, swappable backend" framing
  (OBSERVABILITY.md's "or equivalent" wording for the trace backend, not the instrumentation layer).
- *No SDK, only structlog + a manual metrics counter*: rejected — cannot produce traces at all,
  and PRD explicitly calls for tracing, not just logs/metrics.

## Decision 2: Metrics endpoint format — Prometheus exposition format

**Decision**: The metrics endpoint (FR-003) serves data in Prometheus's standard exposition format
(via `prometheus-client` or the OTel Prometheus exporter), scrapeable directly by Prometheus.

**Rationale**: PRD §26/OBSERVABILITY.md name Prometheus as the optional profile's metrics backend —
Prometheus's native scrape model expects this format; using anything else would require a
translation layer the PRD does not call for. This is a direct, low-risk inference from the already-
named component, not a new decision requiring human input.

**Alternatives considered**:
- *StatsD push model*: rejected — Prometheus's pull/scrape model is what PRD's named component
  expects; introducing a push gateway adds infrastructure PRD does not call for.

## Decision 3: Correlation ID propagation — structlog contextvars + a standard header

**Decision**: A correlation/request ID is bound into `structlog`'s `contextvars` (already the
mechanism `logging.py` uses, 001) at the start of each request via middleware, generated if absent
from an incoming `X-Request-ID`-style header, and propagated on outgoing calls (API→worker via job
payload, API→external integration via an outgoing header where applicable).

**Rationale**: `structlog.contextvars.merge_contextvars` is already the first processor in
`logging.py`'s `shared_processors` (001, unchanged) — binding a correlation ID here requires no
change to the processor chain, only a middleware that sets the contextvar per-request. This is the
minimal-change path consistent with 017/019's "extend, don't replace" discipline applied to
infrastructure code.

**Alternatives considered**:
- *OpenTelemetry trace-context as the sole correlation mechanism (no separate structlog binding)*:
  rejected — logs must carry the ID even when OTel/tracing is fully disabled (profile off), since
  FR-002 is a "core," not "optional," requirement; relying solely on OTel context would couple a
  core requirement to the optional profile's SDK being active.

## Decision 4: Compose profile as a separate overlay file, not inline in `docker-compose.yml`

**Decision**: The `observability` profile's services (OTel Collector, Prometheus, Grafana, Loki,
Tempo) live in a new `docker-compose.observability.yml`, composed alongside the base `docker-compose.yml` via
Compose's multi-file merge (`docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile
observability up`), rather than adding `profiles: ["observability"]` blocks inline into the existing
`docker-compose.yml`.

**Rationale**: Keeps the base `docker-compose.yml` (already reviewed/stable from 001) untouched in
structure — only `api`/`worker` gain one new optional environment variable
(`OTEL_EXPORTER_ENDPOINT`, empty/unset by default). This directly serves FR-006/FR-011's
independence requirement by making the optional stack's service definitions physically separate,
not just logically gated by a profile tag within the same file — reduces risk of an editing mistake
in the observability section accidentally affecting a core service block.

**Alternatives considered**:
- *Inline `profiles:` tags within the existing `docker-compose.yml`*: rejected — functionally equivalent
  but mixes optional-stack service definitions into the same file as core services, increasing the
  chance a future edit to the observability block accidentally touches a core service; the existing
  `docker-compose.dev.yml`/`docker-compose.staging.yml`/etc. already establish the precedent of separate
  environment-specific Compose files in this repository, so a separate profile file fits the
  established convention.

## Decision 5: Dashboards as code (Grafana provisioning), not manual configuration

**Decision**: Grafana dashboards (FR-007) are checked into the repository as JSON provisioning files
under `infra/observability/grafana/dashboards/`, auto-loaded via Grafana's provisioning mechanism on
container start.

**Rationale**: Constitution XV (Docker-first self-hosting) implies reproducibility — an operator
running `docker compose --profile observability up` for the first time should get working
dashboards immediately, not an empty Grafana instance requiring manual setup. This mirrors
`infra/`'s existing role for infrastructure-as-code in this repository.

**Alternatives considered**:
- *Manual dashboard creation, documented in `OBSERVABILITY.md` as a setup step*: rejected — creates
  a manual, non-reproducible step that contradicts Docker-first self-hosting's zero-source-edit,
  one-command framing already established for the rest of the system (PRD §25's "clone/release
  package + environment configuration + one Compose command" production goal).

## Decision 6: No new dependency beyond OpenTelemetry/Prometheus client libraries

**Decision**: New dependencies are limited to `opentelemetry-sdk`, `opentelemetry-instrumentation-
fastapi`, `opentelemetry-exporter-otlp`, and `prometheus-client` (or the OTel Prometheus exporter,
avoiding a second library if the OTel SDK's own exporter suffices) — all directly implied by PRD
§26's named components, not speculative additions.

**Rationale**: Consistent with this session's "no new dependency unless genuinely justified"
discipline — these are the minimum libraries required to produce data in the format the
already-named backends (Prometheus, OTel Collector) expect; there is no reasonable way to satisfy
FR-003/FR-004 without an OTel-family or Prometheus-family client library, so this is not an
optional/speculative addition.

**Alternatives considered**: None seriously — the dependency choice follows directly from PRD's
already-named target backends, unlike prior features' genuine build-vs-buy decisions (e.g., 010's
cryptography choice among several viable libraries).
