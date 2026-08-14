# Feature Specification: Project Memory

**Feature Branch**: `014-project-memory`

**Created**: 2026-08-14

**Status**: Draft

## Clarifications

### Session 2026-08-14

- Q: `ARCHITECTURE.md`'s 17-module list has no dedicated `memory` module — 012 already built a minimal per-project memory-read hook inside its own `agents` module. Should this feature extend `agents`, or does it need its own new top-level module requiring an ARCHITECTURE.md update? → A: Extend the existing `agents` module — no ARCHITECTURE.md change. Consistent with how 011 (usage/cost) and 013 (approvals) each slotted into an already-named module rather than each spawning a new one (human-confirmed via AskUserQuestion, a genuinely new architecture-scoping decision this feature's own drafting surfaced).

**Input**: User description: "Implement durable project-scoped AI memory with strict isolation and
explicit cross-project authorization. Sources: PRD §16 (Memory — scopes: session/project/
workspace-approved shared context/agent operational memory; project memory isolated by default,
cross-project retrieval requires explicit authorization and must be logged), Constitution IV
(tenant/project isolation), XII (auditability). In scope: project memory records, memory provenance
and timestamps, retrieval scoped by project, explicit cross-project access grant model, revoke
access, agent memory read/write events in audit/run history, retention/delete controls. Out of
scope: global semantic memory across all tenants, invisible cross-project learning, training
foundation models. Dependencies: 012-agents-skills-runs, 013-approval-engine (both prepared this
session, provisional pending human review). Extends 012's `agents` module rather than creating a
new top-level module (human-confirmed via AskUserQuestion, since ARCHITECTURE.md has no dedicated
memory module and 012 already built a minimal memory-read hook this feature formalizes/extends).
Cross-project access grants are a standing administrative permission (a stored grant record,
mirroring 010's Workspace-override-permission pattern), not a per-invocation risk-classified action
routed through 013's approval-request engine — granting access to memory is a human-to-human
administrative decision about what's visible, not an AI action being approved, so it does not fit
013's action-approval shape; 013 remains a provisional dependency because this feature's audit/log
requirement reuses patterns 013 established, and future features may combine both."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - System records project memory with provenance (Priority: P1)

As agent runs (012) execute within a Project, the system durably records relevant memory items
(e.g., prior run outcomes, key context read/written), each carrying provenance (what run/agent
produced it, when) so later runs and human reviewers can trace where a piece of memory came from.

**Why this priority**: Nothing else in this feature has meaning without memory records actually
existing with traceable provenance — retrieval, cross-project grants, and retention all operate on
this foundation.

**Independent Test**: Can be fully tested by an agent run producing a memory item and confirming it
is stored with correct provenance (source run, agent, timestamp) and is retrievable within its own
Project.

**Acceptance Scenarios**:

1. **Given** an agent run (012) executing within a Project, **When** it produces memory-worthy
   context (e.g., a completed run's summary), **Then** a `MemoryRecord` is created with provenance
   (source run id, agent id, timestamp) and the Project it belongs to.
2. **Given** a `MemoryRecord`, **When** any authorized Project member or a subsequent run within the
   same Project inspects/retrieves it, **Then** its provenance is visible alongside its content —
   never content without an origin (backlog acceptance baseline "every memory item has provenance").
3. **Given** a memory-read or memory-write event during a run, **When** it occurs, **Then** it is
   recorded in that run's audit/history (012's `Step`/audit mechanism), consistent with the backlog
   in-scope item "agent memory read/write events in audit/run history."

---

### User Story 2 - Retrieval and isolation hold by default (Priority: P1)

A run or human inspector retrieving memory for Project A never receives memory belonging to Project
B, with no configuration required to achieve this — isolation is the default, not an opt-in.

**Why this priority**: Equal priority to Story 1 — PRD §16's core guarantee ("project memory is
isolated by default") is this feature's central safety property; memory that leaks across Projects
by default would be a direct Constitution IV violation, not a minor gap.

**Independent Test**: Can be fully tested by creating memory in two different Projects and
confirming a retrieval scoped to Project A never includes Project B's records, with zero
configuration needed to achieve this isolation.

**Acceptance Scenarios**:

1. **Given** memory records in Project A and Project B, **When** a run or member retrieves memory
   scoped to Project A, **Then** only Project A's records are returned — by default, with no grant
   needed to achieve this baseline isolation (backlog acceptance baseline "Project A memory is
   inaccessible from Project B by default").
2. **Given** no cross-project grant exists between two Projects, **When** any retrieval attempt
   implies wanting the other Project's memory, **Then** it simply returns nothing from that other
   Project — there is no path that could accidentally leak it (mirrors 012's US4 scenario 3
   "structural, not policy-checked" framing for the no-grant-exists case).

---

### User Story 3 - Administrator grants and revokes explicit cross-project access (Priority: P2)

An authorized administrator (Project or Workspace scope, per permitted scope) grants Project B
explicit, logged read access to Project A's memory for a stated reason, and can revoke that grant
later, immediately stopping further cross-project reads.

**Why this priority**: Second priority — this is the explicit exception to Story 2's default, valued
but not required for the feature's core safety property to hold; a system with isolation but no
grant mechanism is still safe, just less flexible.

**Independent Test**: Can be fully tested by an administrator creating a grant from Project A to
Project B, confirming Project B can now retrieve Project A's memory (logged), then revoking it and
confirming access stops immediately.

**Acceptance Scenarios**:

1. **Given** an authorized administrator with access to both Projects' governing scope, **When**
   they create a grant allowing Project B to read Project A's memory, **Then** the grant is stored,
   and every subsequent cross-project read under it is logged (backlog acceptance baseline
   "cross-project reads require an explicit authorized grant").
2. **Given** an active grant, **When** a run or member in Project B retrieves memory including
   Project A's granted records, **Then** the retrieval succeeds and is logged with which grant
   authorized it.
3. **Given** an active grant, **When** the administrator revokes it, **Then** subsequent retrieval
   attempts from Project B against Project A's memory immediately stop succeeding — no grace period,
   no cached bypass (backlog acceptance baseline "revoke access").
4. **Given** a non-administrator attempts to create or revoke a grant, **When** submitted, **Then**
   the system denies the action.

---

### User Story 4 - Authorized member manages memory retention (Priority: P3)

An authorized Project member configures a retention policy (e.g., auto-expire after N days) for
their Project's memory, or explicitly deletes a specific memory record, and both actions are
enforceable (expired/deleted records become genuinely unretrievable, not just hidden).

**Why this priority**: Lowest priority — retention/deletion controls are a data-governance
refinement; the feature's core value (durable, isolated, provenance-tracked memory) is complete
without them, though they matter for long-term operational hygiene.

**Independent Test**: Can be fully tested by setting a short retention window, confirming records
older than it become unretrievable, and by explicitly deleting a record and confirming it is
immediately gone from retrieval.

**Acceptance Scenarios**:

1. **Given** an authorized member sets a retention policy of N days for their Project, **When** a
   memory record exceeds that age, **Then** it becomes unretrievable through normal retrieval paths
   (backlog acceptance baseline "deletion and access revocation are enforceable").
2. **Given** a specific memory record, **When** an authorized member explicitly deletes it, **Then**
   it is immediately unretrievable, and the deletion itself is auditable (who, when, which record).
3. **Given** a deleted or expired record, **When** any grant (Story 3) previously exposed it
   cross-project, **Then** it is equally unretrievable through that cross-project path — deletion
   applies uniformly, not only to same-Project retrieval.

---

### Edge Cases

- What happens when a grant from Project A to Project B is created, then Project A's memory record
  in question is later deleted (Story 4)? The deleted record is unretrievable everywhere, including
  through the still-active grant (User Story 4 scenario 3) — a grant authorizes visibility of
  whatever currently exists, it does not preserve deleted content.
- What happens when a cross-project grant references a Project that is later archived (003's
  archival concept)? Not explicitly required to change grant behavior — archival is a separate
  concept from memory access; if the archived Project's own access rules (003) already block
  reads, that naturally also blocks memory retrieval through the grant, without this feature needing
  its own archival-awareness logic.
- What happens when the same administrator scope has authority over both Project A and Project B
  (e.g., both in the same Workspace)? The grant mechanism still requires an explicit action — same-
  Workspace membership alone does NOT imply an automatic cross-project memory grant (PRD §16
  "explicit authorization," User Story 2 scenario 1's "no configuration required" applies to
  isolation, not to granting).
- What happens to memory records belonging to a Project once that Project itself is permanently
  removed — not applicable, since no prior feature in this session's queue defines Project deletion
  (003 has archival, not deletion); this feature does not need to define memory-cleanup-on-
  Project-deletion behavior that doesn't yet have a triggering mechanism.
- What happens when a run attempts to write memory to a Project other than the one it's executing
  in? Rejected — a run's memory writes are always scoped to its own executing Project, mirroring
  012's FR-016 structural isolation for reads, applied here to writes.
- What happens when a grant is revoked while a run is in the middle of a cross-project read? Not
  reachable as a distinct race condition — 012's execution model (012's research.md Decision 2) is
  synchronous within a single request/step, so a memory retrieval call either completes its single
  grant-checked query before revocation commits, or the revocation commits first and the next query
  sees it gone; there is no long-running read that could span a revocation mid-flight.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST record project-scoped memory items (`MemoryRecord`) produced during
  agent runs (012), each carrying provenance: source run id, agent id, and timestamp.
- **FR-002**: A `MemoryRecord`'s provenance MUST be visible alongside its content whenever
  retrieved, never separable or omittable (backlog acceptance baseline, User Story 1 scenario 2).
- **FR-003**: Every memory read or write event occurring during a run MUST be recorded in that run's
  existing audit/history mechanism (012's `Step`), not a separate untracked side channel.
- **FR-004**: Memory retrieval scoped to a Project MUST, by default, return only that Project's own
  records — no configuration or setup step is required to achieve this baseline isolation (backlog
  acceptance baseline, User Story 2 scenario 1).
- **FR-005**: In the absence of an explicit cross-project grant (FR-006), no retrieval path may
  return another Project's memory records — this MUST be structurally true (no code path exists),
  not merely policy-checked, consistent with 012's FR-016 precedent applied to memory specifically.
- **FR-006**: The system MUST allow an authorized administrator (with governing access to both the
  source and target Project's scope) to create an explicit grant permitting one Project to read
  another's memory records.
- **FR-007**: Every cross-project memory read performed under a grant MUST be logged, recording
  which grant authorized it (Constitution XII, backlog acceptance baseline).
- **FR-008**: The system MUST allow an authorized administrator to revoke a grant, after which
  subsequent cross-project retrieval attempts under it MUST fail immediately — no grace period
  (User Story 3 scenario 3).
- **FR-009**: Grant creation and revocation MUST be restricted to an authorized administrator scope
  — a Project member without that authority MUST be denied (User Story 3 scenario 4).
- **FR-010**: The system MUST allow an authorized Project member to configure a retention policy
  (age-based expiry) for their Project's memory records.
- **FR-011**: A memory record exceeding its Project's retention window MUST become unretrievable
  through all retrieval paths, including any active cross-project grant (User Story 4 scenarios 1,
  3).
- **FR-012**: The system MUST allow an authorized Project member to explicitly delete a specific
  memory record, making it immediately unretrievable everywhere, with the deletion itself auditable
  (User Story 4 scenario 2).
- **FR-013**: A run MUST only be able to write memory records scoped to the Project it is executing
  in — no run may write to another Project's memory (Edge Cases).
- **FR-014**: The system MUST NOT reveal a memory record's existence or content to a user without
  valid Project access (or a valid grant, per FR-006), consistent with the non-enumeration
  discipline established in 002-013.
- **FR-015**: Cross-project grant creation MUST be an explicit administrative action — shared
  Workspace/Organization membership between two Projects MUST NOT itself imply or auto-create a
  grant (Edge Cases).

### Key Entities

- **MemoryRecord**: Belongs to exactly one Project. Has content, provenance (source `run_id`,
  `agent_id`, timestamp — referencing 012's `AgentRun` the way 011's `AiUsageRecord` denormalizes
  provider/model, not necessarily a hard FK, to survive independently of run retention if their
  lifecycles diverge — a plan-level detail). Has a `deleted_at`/expiry-evaluated-at-read-time state
  for FR-011/FR-012.
- **MemoryAccessGrant**: References a source Project and a target Project. Has granted-by actor,
  reason/rationale, created timestamp, and revoked timestamp (nullable — presence means active,
  mirroring 010's narrow-only-override delta-table precedent of "presence/absence as the state,"
  applied here to grant validity).
- **MemoryRetentionPolicy**: Belongs to exactly one Project. Has a retention-window duration (age-
  based).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero cross-project memory reads succeed without an active grant, verified by a
  representative negative-path test suite with multi-Project fixtures (FR-005, SC mirrors 012's
  SC-003 memory-isolation pattern extended to this feature's full grant model).
- **SC-002**: 100% of memory records carry provenance visible on retrieval, verified by a
  representative test suite (FR-002).
- **SC-003**: 100% of cross-project reads performed under a grant produce a log entry identifying
  the authorizing grant, verified by a representative test suite (FR-007).
- **SC-004**: A revoked grant blocks 100% of subsequent cross-project retrieval attempts, with no
  observable grace period, verified by a representative test (FR-008, SC-004 mirrors 010's
  credential-rotation-immediacy expectations applied to grants).
- **SC-005**: 100% of expired or explicitly deleted memory records are unretrievable through every
  retrieval path, including cross-project grants, verified by a representative test suite (FR-011,
  FR-012).

## Assumptions

- This feature extends 012's `agents` module rather than introducing a new top-level module
  (human-confirmed via AskUserQuestion, since `ARCHITECTURE.md` has no dedicated `memory` module and
  012 already built a minimal memory-read hook this feature formalizes).
- Cross-project grants (Story 3) are a standing administrative permission record, not a
  per-invocation action routed through 013's approval-request engine — granting visibility is a
  human administrative decision about what's visible, architecturally closer to 010's
  Workspace-override-permission pattern than to 013's per-action risk-classified approval flow
  (documented in Input, a design-shape choice made while drafting this spec, not left ambiguous).
- "Authorized administrator" for grant creation (FR-006, FR-009) requires governing access to BOTH
  the source and target Project's scope (e.g., a Workspace OWNER whose Workspace contains both
  Projects, or an Organization OWNER) — a plan-level detail of exactly which role satisfies "governs
  both," not a new RBAC decision, following 004's existing role hierarchy.
- "Authorized Project member" for retention/deletion (Story 4) follows the same permitted-scope
  pattern as 010/012's administrative actions — a plan-level mapping onto 004's existing roles.
- This feature builds on 012/013's patterns as provisional dependencies (both prepared this session
  pending human review) — if human review of either materially changes the `AgentRun`/`Step` shape
  or introduces a different audit mechanism, this feature requires revalidation. 013 remains a
  listed dependency for its audit/logging pattern precedent even though grants do not route through
  its approval-request flow.
- Session and workspace-approved-shared-context memory scopes (PRD §16) are not built by this
  feature — this feature implements the `project` scope (durable, isolated, grantable) and reuses
  012's existing per-run `agent operational memory` concept as-is; `session` scope (ephemeral,
  request-lifetime memory) has no persistence requirement this feature needs to satisfy, consistent
  with the backlog's explicit non-goal framing (no global/cross-tenant memory).
