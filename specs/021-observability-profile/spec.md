# Feature Specification: Observability Profile

**Feature Branch**: `021-observability-profile`

**Created**: 2026-08-14

**Status**: Draft

**Input**: User description: "Provide an optional operations profile for metrics, tracing and
dashboards without making it mandatory for basic self-hosting. Sources: PRD §26 (Observability —
Core: structured logs, health/readiness endpoints, metrics endpoint, correlation/request IDs, audit
logs; Optional profile: OpenTelemetry Collector, Prometheus, Grafana, Loki/Tempo or equivalent),
docs/architecture/OBSERVABILITY.md (authoritative — Core always enabled: structured JSON logs in
non-dev environments, request/correlation IDs, /health/live and /health/ready [already implemented,
001], metrics endpoint, AgentRun/external integration execution IDs, audit trail; Optional Compose
profile `observability`: OpenTelemetry Collector, Prometheus, Grafana, Loki and/or Tempo — 'Agenith
must remain functional when this profile is disabled'; Sensitive data section: no provider API
keys, reset tokens, passwords, full auth headers or unnecessary project content in telemetry),
ARCHITECTURE.md (already names 'optional observability stack' as a system component, correlation
IDs across API/worker/run/integration logs already listed as an implementation note). Dependency:
001-foundation-monorepo-infra (implemented — structlog-based logging.py, /health/live and
/health/ready already exist, Docker Compose base already exists). In scope: OpenTelemetry
instrumentation hooks, metrics endpoint, optional Compose profile for Prometheus/Grafana, trace
backend/profile choice documented, dashboards for API/worker/basic infra, correlation/request/run
identifiers, operational docs. Out of scope: mandatory heavyweight stack, full enterprise SIEM. This
feature is a direct, already-decided architecture implementation — OBSERVABILITY.md and
ARCHITECTURE.md leave no open product/security/architecture decision for this feature to resolve;
it operationalizes what is already specified."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Operator runs Agenith with zero observability profile enabled (Priority: P1)

An operator self-hosting Agenith with just the core Compose stack (no `observability` profile) gets
a fully functional system: structured logs, health endpoints, a metrics endpoint, and correlation
IDs — all "core" per OBSERVABILITY.md — without needing to run or configure Prometheus/Grafana/OTel
Collector at all.

**Why this priority**: This is the feature's central constraint (backlog: "without making it
mandatory for basic self-hosting") — if core observability requires the optional stack, the
feature has failed its own defining requirement.

**Independent Test**: Start the base Compose stack without the `observability` profile; confirm
structured logs, `/health/live`, `/health/ready`, and the metrics endpoint all function; confirm no
error or degraded behavior from the absence of Prometheus/Grafana/OTel Collector.

**Acceptance Scenarios**:

1. **Given** an operator runs `docker compose up` without the `observability` profile, **When** the
   system starts, **Then** the API, worker, and web services start and reach healthy state exactly
   as they do today (no new hard dependency introduced).
2. **Given** the core stack is running without the profile, **When** a request is made to the API,
   **Then** a structured JSON log line is emitted (non-dev environments) containing a correlation/
   request ID, with no requirement that anything be listening for it.
3. **Given** the core stack is running without the profile, **When** the metrics endpoint is
   queried, **Then** it returns metrics data (even if nothing external is scraping it) — the
   endpoint's existence and function do not depend on the optional profile being enabled.

---

### User Story 2 - Operator enables the observability profile for metrics, tracing and dashboards (Priority: P1)

An operator who wants operational visibility enables the `observability` Compose profile, gaining
OpenTelemetry Collector, Prometheus, Grafana, and a trace backend (Loki/Tempo or equivalent),
without editing any application code.

**Why this priority**: Equal priority to Story 1 — this is the feature's actual delivered
capability; a system that only proves it works without observability but never actually provides it
is incomplete.

**Independent Test**: Enable the `observability` Compose profile; confirm Prometheus scrapes the
metrics endpoint, Grafana dashboards render API/worker/infra data, and traces/logs correlate via
request/run identifiers — all without any change to `apps/api` or `apps/web` source code.

**Acceptance Scenarios**:

1. **Given** an operator enables the `observability` Compose profile, **When** the profile's
   services start, **Then** Prometheus, Grafana, an OpenTelemetry Collector, and a trace/log backend
   (Loki/Tempo or equivalent) become available, with zero source-code changes required to activate
   them (backlog acceptance baseline "profile can be enabled without application code changes").
2. **Given** the profile is enabled, **When** Prometheus is configured to scrape the API's metrics
   endpoint, **Then** it successfully collects metrics (the endpoint's shape was already proven
   functional in Story 1, independent of any scraper existing).
3. **Given** the profile is enabled, **When** an operator opens Grafana, **Then** pre-built
   dashboards for the API, worker, and basic infrastructure (Postgres/Redis/RustFS) are already
   available, not requiring the operator to build them from scratch (backlog: "Dashboards for API/
   worker/basic infra").
4. **Given** the profile is enabled, **When** an agent run (012) or external integration call (016)
   occurs, **Then** its execution/correlation identifier is visible in the resulting traces/logs,
   allowing an operator to correlate that specific run with the system telemetry it produced
   (backlog acceptance baseline "agent runs can be correlated with system telemetry").

---

### User Story 3 - No sensitive data is exported to telemetry (Priority: P1)

Regardless of whether the observability profile is enabled, no secret, credential, token, or
unnecessary project content ever appears in logs, metrics, or traces.

**Why this priority**: Equal priority to Stories 1-2 — this is a hard security constraint
(OBSERVABILITY.md's explicit "Sensitive data" section, Constitution XI) that must hold whether or
not anyone is actively looking at the telemetry; a leak here is a security incident regardless of
priority framing, but it is listed at P1 (not elevated further) because it is a constraint on
Stories 1-2's behavior, not a separate deliverable.

**Independent Test**: Trigger representative flows touching credentials (010's BYOK secrets),
session tokens (002), and password-reset tokens (002); inspect resulting logs/metrics/traces;
confirm none contain the raw sensitive value.

**Acceptance Scenarios**:

1. **Given** a request that would touch a stored AI provider credential (010), **When** any log/
   metric/trace is emitted for that request, **Then** the credential value never appears — at most
   an opaque reference (e.g., credential ID), never the secret itself (backlog acceptance baseline
   "no secrets/PII are exported by default").
2. **Given** a request carrying a session cookie or auth header, **When** any log/metric/trace is
   emitted, **Then** the full header/token value never appears (OBSERVABILITY.md's explicit
   "Sensitive data" list: "full auth headers").
3. **Given** a request involving Project content (an Idea's body, a Task's description), **When**
   any log/metric/trace is emitted, **Then** it does not include that content beyond what is
   operationally necessary (e.g., an entity ID is fine; the entity's full text content is not).

---

### Edge Cases

- What happens when the `observability` profile is enabled after the core stack has already been
  running (not a fresh start)? The profile's services (Prometheus, Grafana, OTel Collector, trace
  backend) MUST be able to attach to the already-running core services without requiring their
  restart — metrics/health endpoints are always-on regardless of when a scraper appears (User Story
  1 scenario 3's framing extended).
- What happens when the observability profile's own services (Prometheus, Grafana, etc.) fail or
  are unreachable? The core system (API/worker/web) MUST continue functioning normally — the
  optional profile is additive, never a dependency of the core system's own health (OBSERVABILITY.md
  "Agenith must remain functional when this profile is disabled," extended to "when it fails after
  being enabled").
- What happens to correlation/request IDs when a request spans multiple services (e.g., API →
  worker for an async job, or API → external GitHub call per 016)? The same correlation identifier
  MUST propagate across that boundary so the full flow can be reconstructed from telemetry alone
  (ARCHITECTURE.md's existing implementation note: "correlation IDs across API, worker, run and
  integration logs").
- What happens when an operator wants to swap the trace backend (Loki/Tempo "or equivalent," per
  PRD §26/OBSERVABILITY.md's own explicitly open wording)? This feature documents Loki/Tempo as the
  default choice with rationale (Constitution VII-adjacent replaceability, though this is
  infrastructure configuration rather than a ported domain abstraction) — the Compose profile's
  services are swappable by an operator editing Compose configuration, not by this feature building
  a runtime-pluggable abstraction layer (out of scope, no application code depends on which trace
  backend is chosen).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST emit structured JSON logs in non-development environments, continuing
  001's existing `structlog`-based logging (already implemented) — this feature does not replace
  that mechanism, only ensures every log line carries a correlation/request ID (FR-002).
- **FR-002**: Every API request MUST be associated with a correlation/request identifier, present in
  every structured log line emitted while handling that request, generated if not supplied by the
  caller and propagated if supplied (e.g., via an incoming header).
- **FR-003**: The system MUST expose a metrics endpoint, always available regardless of whether the
  `observability` Compose profile is enabled (User Story 1 scenario 3).
- **FR-004**: The system MUST instrument the API and worker with OpenTelemetry hooks sufficient to
  produce traces and metrics consumable by the optional profile's collector, without requiring the
  profile to be enabled for the instrumentation itself to exist (instrumentation is core; the
  collector/visualization stack is optional).
- **FR-005**: The system MUST provide a Docker Compose profile named `observability` that, when
  enabled, brings up an OpenTelemetry Collector, Prometheus, Grafana, and a trace/log backend
  (Loki/Tempo or equivalent), with zero required changes to application source code to activate
  (User Story 2 scenario 1).
- **FR-006**: The core system (API, worker, web, and their base dependencies) MUST start, reach
  healthy state, and function fully identically in all three of these conditions: the
  `observability` profile never enabled, the profile enabled and its services healthy, and the
  profile enabled but its services later failing or becoming unreachable (User Story 1 scenario 1,
  Edge Cases, CHK001) — independence is not limited to the profile-never-enabled case.
- **FR-007**: When the `observability` profile is enabled, Grafana MUST be pre-provisioned with
  dashboards covering the API, the worker, and basic infrastructure (Postgres/Redis/RustFS) — an
  operator MUST NOT need to build dashboards from scratch to get baseline visibility (User Story 2
  scenario 3).
- **FR-008**: Every AgentRun (012) execution and every external integration call (016) MUST carry an
  execution/correlation identifier that appears in the resulting telemetry, allowing that specific
  run or call to be correlated with system-level traces/logs/metrics (User Story 2 scenario 4,
  backlog acceptance baseline).
- **FR-009**: No log, metric, or trace emitted by the system MAY contain a raw credential, session
  token, password-reset token, or full auth header value — at most an opaque reference (an ID) to
  such data MAY appear (User Story 3, OBSERVABILITY.md Sensitive data section, Constitution XI).
  "Unnecessary Project content" is defined concretely as: entity identifiers (IDs) ARE permitted in
  telemetry; entity body/content fields (an Idea's text, a Task's description, a comment's body, a
  file's contents) are NOT permitted (CHK003). This rule applies identically to error/exception
  telemetry — an exception message or stack trace MUST NOT be logged/traced verbatim if it could
  contain an interpolated secret or content value; exception handling in code that touches
  credentials/tokens/content MUST sanitize the exception message before it is logged (CHK004).
- **FR-010**: A correlation identifier MUST propagate across service/process boundaries within a
  single logical flow (API → worker, API → external integration call) so that flow can be
  reconstructed from telemetry alone (Edge Cases). For work that does not originate from a single
  inbound API request (e.g., a periodic/scheduled job with no originating request), the system MUST
  generate a fresh correlation identifier at the start of that job so the same reconstruction
  guarantee holds — every unit of work has exactly one correlation identifier, whether inherited
  from an inbound request or self-generated (CHK005).
- **FR-011**: The system MUST NOT require the `observability` profile's services to be healthy or
  even running for the core system to remain healthy (FR-006, Edge Cases — profile failure
  isolation).
- **FR-012**: The system MUST document the operational setup and trade-offs of the observability
  profile (enabling it, what each component does, the Sensitive data constraint) in operator-facing
  documentation, extending the already-existing `docs/architecture/OBSERVABILITY.md` rather than
  duplicating it elsewhere (backlog: "Operational docs").

### Key Entities

- **CorrelationContext**: Not a persisted database entity — a request-scoped identifier
  (correlation/request ID) propagated through `structlog`'s context binding (001's existing
  mechanism) and, where applicable, OpenTelemetry's trace-context propagation across service
  boundaries (FR-002, FR-010).
- **MetricsEndpoint**: An HTTP endpoint (not a stored entity) exposing instrumentation data in a
  scrape-able format, always present regardless of profile state (FR-003).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of core-stack startup/health/functional behavior is identical whether the
  `observability` profile is enabled or disabled, verified by running the same representative test
  suite against both configurations (FR-006, FR-011, backlog acceptance baseline "Core system runs
  without observability profile").
- **SC-002**: Zero application source-code changes are required between enabling and disabling the
  `observability` profile — verified by inspecting that the profile toggle is entirely a Compose/
  configuration-level change (FR-005, backlog acceptance baseline "Profile can be enabled without
  application code changes").
- **SC-003**: Zero occurrences of a raw secret/credential/token/full-auth-header/unnecessary-content
  value across a representative sampled set of logs, metrics, and traces generated during a
  representative test run touching all of 010/002/006's sensitive-data-adjacent flows (FR-009,
  backlog acceptance baseline "No secrets/PII are exported by default").
- **SC-004**: 100% of a representative set of AgentRun executions and external integration calls
  produce telemetry containing their execution/correlation identifier, verified by a representative
  test suite (FR-008, backlog acceptance baseline "Agent runs can be correlated with system
  telemetry").
- **SC-005**: 100% of a representative set of multi-service request flows (API→worker,
  API→external integration) preserve the same correlation identifier across the boundary, verified
  by a representative test suite (FR-010).

## Assumptions

- This feature extends existing cross-cutting infrastructure (001's `logging.py`, `config.py`,
  `health/` module, and the base `docker-compose.yml`) rather than introducing a new backend module under
  `apps/api/src/agenith/` — `ARCHITECTURE.md` already treats observability as an infrastructure/
  operational concern, not a domain module, consistent with this being infrastructure work rather
  than business-logic work.
- No AskUserQuestion-level decision was required for this feature — OBSERVABILITY.md and PRD §26
  already fully specify the core/optional split, the specific optional-profile components
  (OpenTelemetry Collector, Prometheus, Grafana, Loki/Tempo), and the sensitive-data constraint. This
  feature operationalizes an already-approved architecture rather than making new architectural
  choices.
- "Loki and/or Tempo" (PRD's own explicitly open wording) is resolved for this spec as "both,
  documented as the default pairing" (Loki for logs, Tempo for traces) since Grafana's own dashboard
  ecosystem is built around that pairing and OBSERVABILITY.md explicitly allows "or equivalent" —
  this is an operational/infrastructure default, not a product decision, and remains swappable by an
  operator (Edge Cases) without impacting application code.
- Dashboards (FR-007) are provisioned as Grafana dashboard-as-code (JSON/provisioning files checked
  into the repository), not manually clicked together, consistent with Constitution XV's
  Docker-first, reproducible self-hosting principle.
- This feature does not depend on any prior feature's human review to be design-sufficient — its
  only listed dependency (001) is fully implemented (not merely designed), so no
  `PROVISIONAL_DESIGN_DEPENDENCY` applies here, unlike most other features prepared this session.
