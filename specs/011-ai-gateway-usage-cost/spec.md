# Feature Specification: AI Gateway, Usage & Cost

**Feature Branch**: `011-ai-gateway-usage-cost`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Create the unified AI invocation gateway, provider adapters and
auditable usage/cost estimation. Sources: PRD §17 (AI Gateway — unified provider architecture,
usage telemetry: provider/model/input-output tokens/latency/estimated cost/organization-workspace-
project/user/agent-skill-run), §15 (Agent Runs — cost estimates surfaced per-run, but AgentRun
itself is 012's entity, not yet built), Constitution VII (domain rules don't depend on vendors —
adapter pattern), VIII (administrator-governed AI — usage MUST capture provider/model/usage/
latency/cost when available), XI (security by default), XII (auditability). In scope: unified
chat/stream interface, provider adapters for configured initial providers (OpenAI/Anthropic/Google
Gemini/NVIDIA, per 010's registry), timeout/retry/error normalization, usage capture (provider/
model/input/output/time), estimated cost calculation using admin-maintained pricing metadata, usage
by user/project/agent/skill, basic usage/cost dashboard. Out of scope: autonomous task creation, AI
billing/charging users, agent orchestration (012). Dependency: 010-ai-provider-model-catalog
(prepared this session, provisional pending human review). This feature has no product-facing
chat/agent UI trigger of its own in this session's queue — 012 (agents/skills/runs) and 013
(approval engine) are the future callers; 011 builds the gateway/adapters/usage-ledger as an
internal capability plus its own basic usage/cost dashboard (the one user-facing surface explicitly
in the backlog's scope), consistent with PRD §15's AgentRun being a distinct, not-yet-built entity
this feature's usage records do not require."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gateway invokes a configured model and normalizes the response (Priority: P1)

An internal caller (any future feature needing an AI completion — none exist yet in this session's
built queue, so this story is exercised via a minimal test/internal-only trigger endpoint) requests
a chat completion against a model from 010's effective catalog; the gateway selects the correct
provider adapter, sends the request, and returns a normalized response regardless of which
underlying provider served it.

**Why this priority**: The gateway's core value — a single interface hiding provider differences —
is meaningless without at least one working invocation path; every other story (usage capture, cost
estimation, dashboard) observes what this story produces.

**Independent Test**: Can be fully tested by invoking the gateway against each configured provider
adapter with a minimal prompt and confirming a normalized response shape regardless of provider.

**Acceptance Scenarios**:

1. **Given** a model enabled in 010's effective catalog for the caller's Workspace, **When** the
   gateway is invoked with a prompt, **Then** it selects the correct provider adapter (by the
   model's `provider` field) and returns a normalized response (content, finish reason, token
   counts when the provider reports them).
2. **Given** a model NOT in the caller's effective catalog (010's eligibility rules), **When** the
   gateway is invoked, **Then** it MUST reject the request before any provider call is made
   (backlog acceptance baseline "users cannot invoke unapproved models," enforced here at
   invocation time, complementing 010's catalog-eligibility-at-selection-time enforcement).
3. **Given** a provider call that times out or errors, **When** the gateway handles it, **Then** it
   MUST normalize the error into a consistent shape (not leak raw provider-specific error formats)
   and MUST NOT silently retry indefinitely — a bounded retry policy applies.
4. **Given** a streaming request, **When** the gateway proxies a provider's streamed response,
   **Then** the caller receives a normalized stream of chunks regardless of the underlying
   provider's own streaming protocol differences.

---

### User Story 2 - Every completed invocation records usage (Priority: P1)

After a gateway invocation completes (successfully or with a provider-reported error), the system
records a usage entry capturing provider, model, token counts (when reported), latency, and the
tenancy/actor context (organization/workspace/project/user) the invocation was made on behalf of.

**Why this priority**: Equal priority to Story 1 — an invocation gateway with no usage record is
unauditable and ungoverned, directly undermining Constitution VIII/XII; this is not an optional
add-on, it is the accountability mechanism the gateway's entire purpose depends on.

**Independent Test**: Can be fully tested by invoking the gateway (Story 1) and confirming exactly
one usage record is created per completed invocation, with correct provider/model/tenancy fields.

**Acceptance Scenarios**:

1. **Given** a successful gateway invocation, **When** it completes, **Then** a usage record is
   created capturing provider, model, input/output token counts (when the provider reports them),
   latency, and the organization/workspace/project/user context (backlog acceptance baseline "every
   completed invocation records usage when provider returns it").
2. **Given** a provider call that fails after being sent (e.g., mid-stream error), **When** the
   gateway handles it, **Then** a usage record is still created reflecting what was actually
   consumed/reported (partial token counts if the provider reported any before failing), not
   silently dropped.
3. **Given** a provider call that never reaches the provider (rejected at Story 1 scenario 2's
   catalog check, or fails before any network call), **When** this happens, **Then** no usage record
   is created — usage capture reflects actual provider interaction, not rejected attempts.
4. **Given** a usage record, **When** any user without access to its organization/workspace/project
   context queries usage data, **Then** the system denies access, non-enumerating (Constitution IV).

---

### User Story 3 - Estimated cost is calculated and clearly labeled (Priority: P2)

Using administrator-maintained pricing metadata (per-provider, per-model rate), the system
calculates an estimated cost for each usage record and clearly labels it as an estimate, never as a
guaranteed billing figure.

**Why this priority**: Second priority — cost estimation is a derived enrichment of Story 2's raw
usage data, valuable but not blocking the gateway's core invocation/audit function.

**Independent Test**: Can be fully tested by configuring pricing metadata for a model, invoking the
gateway, and confirming the resulting usage record carries a cost estimate consistent with the
configured rate and reported token counts.

**Acceptance Scenarios**:

1. **Given** pricing metadata configured for a model (input/output rate), **When** a usage record is
   created for that model, **Then** an estimated cost is calculated from the reported token counts
   and the configured rate.
2. **Given** no pricing metadata configured for a model, **When** a usage record is created for it,
   **Then** the cost field is explicitly marked as unavailable (not silently zero or omitted without
   explanation) — a missing rate MUST be distinguishable from a genuinely free/zero-cost outcome.
3. **Given** any displayed cost figure anywhere in the system, **When** a user views it, **Then** it
   is labeled as an estimate (backlog acceptance baseline "cost is clearly labeled estimate") —
   never presented as an actual billed amount, consistent with the explicit "AI billing/charging
   users" non-goal.

---

### User Story 4 - Basic usage/cost dashboard (Priority: P3)

An authorized user views a basic dashboard summarizing AI usage and estimated cost, scoped to the
organization/workspace/project contexts they have access to.

**Why this priority**: Lowest priority — a visualization layer over Stories 2-3's already-captured
data; the underlying capture/estimation has full value even before a dashboard exists to display it.

**Independent Test**: Can be fully tested by generating several usage records (Story 2) across
different scopes, then confirming the dashboard shows correct aggregates only for scopes the viewer
has access to.

**Acceptance Scenarios**:

1. **Given** usage records across multiple Projects, **When** an authorized Project member views the
   dashboard scoped to their Project, **Then** they see only that Project's usage/cost, aggregated
   by provider/model/user/agent/skill (PRD §17's telemetry dimensions, agent/skill fields populated
   only once 012 exists — until then, always null/absent, consistent with this feature's
   forward-referencing precedent).
2. **Given** a user without access to a Project, **When** they attempt to view its usage dashboard,
   **Then** the system denies access, non-enumerating.
3. **Given** a Workspace or Organization-level view (for roles with that scope), **When** viewed,
   **Then** usage/cost aggregates roll up correctly from the Projects within that scope.

---

### Edge Cases

- What happens when a provider is unreachable entirely (network failure, not a timeout)? Normalized
  as a gateway error (User Story 1 scenario 3's error-normalization requirement covers this
  uniformly — no distinction is required between timeout and unreachability at the requirements
  level).
- What happens when a provider reports token counts inconsistent with what was actually sent (e.g.,
  0 tokens for a non-empty prompt)? The system records what the provider reports, as-is — this
  feature does not attempt to independently verify or correct provider-reported token counts (no
  local tokenizer cross-check required).
- What happens when pricing metadata changes after usage records already exist? Existing usage
  records retain the cost estimate calculated at the time they were created — pricing changes are
  not retroactively applied (an estimate reflects the rate in effect when the invocation happened).
- What happens when the gateway is invoked for a model whose provider credential was rotated (010's
  FR-004) mid-request? Not applicable at the requirements level — a rotation replaces the credential
  atomically; any in-flight request either completed using the credential value it started with, or
  the next request uses the new one — no partial-credential state is exposed to this feature.
- What happens when the retry policy (User Story 1 scenario 3) is exhausted? The invocation is
  recorded as a failed usage record (Story 2 scenario 2) and the caller receives the normalized
  error — no silent infinite retry, no silent swallow.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a unified gateway interface (chat and streaming) that
  abstracts provider-specific request/response formats behind one normalized shape (Constitution
  VII).
- **FR-002**: The gateway MUST select the provider adapter based on the requested model's `provider`
  field (010's catalog), routing to the correct underlying provider automatically.
- **FR-003**: The gateway MUST reject any invocation request for a model outside the caller's
  effective catalog (010's Workspace-scoped eligibility) before making any provider network call
  (User Story 1 scenario 2).
- **FR-004**: The gateway MUST apply a bounded timeout and a bounded retry policy to provider calls,
  never retrying indefinitely (User Story 1 scenario 3, Edge Cases).
- **FR-005**: The gateway MUST normalize provider-specific error responses into a consistent error
  shape, never leaking raw provider error formats to callers.
- **FR-006**: The system MUST create exactly one usage record per completed invocation attempt that
  reaches a provider (whether it succeeds or fails after being sent), capturing provider, model,
  input/output token counts when reported, latency, and organization/workspace/project/user context
  (FR labeled per backlog acceptance baseline, User Story 2 scenarios 1-2). For a streaming
  invocation, exactly one usage record MUST be created at stream completion (whether the stream
  ends normally or is terminated by an error) — never one record per chunk, and never zero records
  for a stream that reached a provider.
- **FR-007**: The system MUST NOT create a usage record for a request rejected before reaching a
  provider (FR-003's catalog rejection) (User Story 2 scenario 3).
- **FR-008**: The system MUST calculate an estimated cost for a usage record when pricing metadata
  is configured for that provider/model, derived from reported token counts and the configured rate.
- **FR-009**: When no pricing metadata is configured for a model, the system MUST mark the usage
  record's cost as explicitly unavailable, distinguishable from a zero-cost outcome (User Story 3
  scenario 2).
- **FR-010**: Every user-facing display of a cost figure MUST be labeled as an estimate, never
  presented as a guaranteed or actual billed amount (User Story 3 scenario 3).
- **FR-011**: Pricing metadata changes MUST NOT retroactively alter previously calculated cost
  estimates on existing usage records (Edge Cases).
- **FR-012**: The system MUST provide a basic dashboard showing usage/cost aggregated by provider,
  model, user, and (when populated by a future feature) agent/skill, scoped to the viewer's
  authorized organization/workspace/project context (User Story 4).
- **FR-013**: The system MUST NOT reveal usage/cost data for an organization/workspace/project the
  requesting user lacks access to, consistent with the non-enumeration discipline established in
  002-010 (User Story 2 scenario 4, User Story 4 scenario 2).
- **FR-014**: Usage records MUST be immutable once created — no update path exists for a completed
  usage record's captured metrics (Constitution XII, auditability — a usage/cost ledger is not
  editable after the fact).
- **FR-015**: The gateway MUST NOT autonomously trigger any invocation on its own — every invocation
  MUST originate from an identifiable calling context (a human-initiated action or a future
  approved agent/skill run, 012/013's scope), consistent with Constitution II/III (backlog non-goal:
  no autonomous task creation).

### Key Entities

- **AiUsageRecord**: References the provider, model (010's catalog entry), and
  organization/workspace/project/user context. Has input/output token counts (nullable, provider-
  dependent), latency, success/failure status, estimated cost (nullable when unpriced), and a
  timestamp. Immutable after creation (FR-014). Has nullable `agent_id`/`skill_id`/`run_id` fields —
  structural extensibility points for 012's AgentRun context (PRD §15), always null in this
  feature, mirroring 006/007/008/009's established structural-hook precedent.
- **AiPricingMetadata**: References a provider/model pair. Has input-token rate and output-token
  rate, administrator-maintained (010's Organization OWNER scope, reused here).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of gateway invocations that reach a provider produce exactly one corresponding
  usage record, verified by a representative test suite across success and failure paths (FR-006).
- **SC-002**: Zero gateway invocations succeed against a model outside the caller's effective
  catalog, verified by a representative negative-path test suite (FR-003).
- **SC-003**: 100% of usage/cost dashboard and API responses are scoped to the viewer's authorized
  organization/workspace/project context; zero cross-tenant data leakage, verified by a
  representative test suite (FR-013).
- **SC-004**: 100% of cost figures displayed anywhere carry an explicit estimate label, verified by
  a representative UI/API contract test (FR-010).
- **SC-005**: Zero usage records are ever modified after creation, verified by the absence of any
  update endpoint/method touching `AiUsageRecord` fields (FR-014).

## Assumptions

- This feature has no product-facing chat/agent trigger of its own — 012 (agents/skills/runs) is the
  first feature that will let a human actually initiate a gateway invocation through the product UI.
  This feature builds the gateway, adapters, usage ledger, and dashboard as ready-to-use
  infrastructure, exercised in this feature's own tests via a minimal internal trigger path, not a
  full product-facing chat UI (consistent with the backlog's own "agent orchestration" non-goal —
  that orchestration layer is what will call this gateway).
- `AiUsageRecord`'s `agent_id`/`skill_id`/`run_id` fields are structural hooks only, unpopulated in
  this feature, matching every prior structural-hook precedent this session (006's
  `IdeaValidationArtifact`, 007's `TaskAttachmentRef`/etc., 009's `ai_validation_ref`).
- Pricing metadata management reuses 010's Organization-OWNER-scoped administrator pattern rather
  than introducing a new authorization tier — an Organization OWNER who can manage provider
  credentials and catalog entries also maintains that Organization's pricing metadata.
- This feature builds on 010's patterns as a provisional dependency (prepared this session pending
  human review) — if human review of 010 materially changes the catalog/credential shape, this
  feature requires revalidation.
- No local token-counting/verification is performed — the system trusts provider-reported token
  counts as-is (Edge Cases), consistent with the "no autonomous discovery as source of truth"
  posture 010 already established for provider data generally.
