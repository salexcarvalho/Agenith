# Feature Specification: Agents, Skills & Runs

**Feature Branch**: `012-agents-skills-runs`

**Created**: 2026-08-13

**Status**: Draft

## Clarifications

### Session 2026-08-13

- Q: 012 (agents/skills/runs) precedes 013 (approval engine) in the roadmap (`FEATURE-DEPENDENCIES.yaml` confirms 013 depends on 012, not the reverse), so no real approval-gating mechanism exists yet. PRD §14 defines risk classes and says the first version requires human approval "unless a policy explicitly says otherwise" — but 012 has no policy engine to consult. What can an AgentRun actually do in 012's own scope? → A: READ + GENERATE only, hard-coded in 012 itself, not policy-driven. Agents may read context and produce advisory output (text/suggestions/artifacts) but MUST NOT write to any domain entity (no Idea/Task/Board/GitHub mutation) in this feature. Any risk class beyond GENERATE is entirely out of scope until 013 exists to gate it (human-confirmed via AskUserQuestion, a genuinely new product/security decision — the roadmap ordering itself created this gap, not resolvable from existing sources alone).

**Input**: User description: "Implement the fixed built-in agent/skill catalog plus observable
execution runs, steps and artifacts. Sources: PRD §13 (Agents and skills — official product
capabilities maintained by the Agenith codebase, no arbitrary end-user agent creation, contributors
propose changes via repository workflow; 11 named initial built-in agents: Agenith Orchestrator,
Idea Analyst, Product Analyst, Project Planner, Solution Architect, Specification Reviewer, Task
Writing Assistant, GitHub Assistant, Quality Reviewer, Security Reviewer, Documentation Agent;
Orchestrator may route to specialized agents but gains no permissions beyond the requesting
context; skills are reusable versioned capabilities assigned to agents, governed by risk/approval
policy), §14 (Approval engine — risk classes READ/GENERATE/INTERNAL_WRITE/EXTERNAL_WRITE/
DESTRUCTIVE/SECURITY_SENSITIVE, first version requires human approval unless policy says otherwise
— NOT YET BUILT, this is 013), §15 (Agent Runs — AgentRun containing steps/artifacts/tool-provider-
usage/cost/approvals/result status, users can inspect request/agent-skill-model/context-summary/
artifacts/approval-requirement/cost/outcome), §16 (Memory — session/project/workspace-approved/
agent-operational scopes; project memory isolated by default, cross-project retrieval requires
explicit authorization and logging — full memory system is 014, this feature only needs
per-project memory read hooks), Constitution II (humans own decisions), III (human-in-the-loop),
VIII (administrator-governed AI), IX (agents/skills are controlled capabilities — no arbitrary
end-user upload), XII (auditability). In scope: versioned built-in agents, versioned built-in
skills, no arbitrary end-user agent creation, enable/configure agents/skills within permitted
scopes, orchestrator for planning/delegation suggestions, AgentRun/Step/Event/Artifact model, run
timeline UI, per-project memory read hooks without cross-project reads by default. Out of scope:
remote Claude Code execution, arbitrary user-uploaded executable skills, autonomous implementation.
Dependencies: 011-ai-gateway-usage-cost, 006-ideas (both prepared this session, provisional pending
human review). Action-scope decision resolved via AskUserQuestion: this feature's agents may only
READ context and GENERATE advisory output — no domain-entity write action exists in this feature at
all, since the approval engine (013) that would gate INTERNAL_WRITE/EXTERNAL_WRITE/DESTRUCTIVE/
SECURITY_SENSITIVE actions does not yet exist and building even a temporary write-approval stub
here would pull 013's scope in prematurely."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Authorized member enables an agent/skill for their Project (Priority: P1)

An authorized Project member (or Workspace/Organization admin, per the permitted scope) enables one
or more of the built-in agents/skills for their Project, making them selectable for a run; they can
also disable one previously enabled.

**Why this priority**: Nothing else in this feature has meaning without an agent being enabled
somewhere first — runs, timeline, and orchestration all depend on an enabled agent existing.

**Independent Test**: Can be fully tested by an authorized member enabling a built-in agent for
their Project, confirming it now appears as available, then disabling it and confirming it no
longer does.

**Acceptance Scenarios**:

1. **Given** the fixed catalog of built-in agents (PRD §13's 11 named agents) and their skills,
   **When** an authorized member enables one for their Project, **Then** it becomes available for
   that Project's members to start a run with.
2. **Given** an enabled agent, **When** an authorized member disables it, **Then** it is no longer
   available to start new runs (existing runs already in progress or completed are unaffected —
   history is never retroactively hidden).
3. **Given** an attempt to enable a capability not in the fixed built-in catalog, **When**
   submitted, **Then** the system rejects it — no arbitrary end-user agent/skill can be introduced
   through this feature's configuration surface (Constitution IX, backlog acceptance baseline).
4. **Given** a non-authorized user, **When** they attempt to enable/disable an agent, **Then** the
   system denies the action, non-enumerating where Project access itself is not established.

---

### User Story 2 - Authorized member starts an agent run and inspects it end-to-end (Priority: P1)

An authorized Project member starts a run of an enabled agent (optionally invoking one of its
skills) against a request (e.g., "review this Idea's specification"), and can inspect the
resulting AgentRun's steps, generated artifacts, model/cost usage, and final outcome at any point
during or after execution.

**Why this priority**: Equal priority to Story 1 — an enabled agent that cannot actually run, or
whose run cannot be inspected, delivers no value and violates the backlog's core acceptance baseline
("runs are inspectable end-to-end").

**Independent Test**: Can be fully tested by starting a run against a minimal request, confirming
steps/artifacts/usage appear as the run progresses, and confirming the full timeline remains
inspectable after completion.

**Acceptance Scenarios**:

1. **Given** an enabled agent, **When** an authorized member starts a run with a request, **Then** an
   AgentRun is created recording the requester, agent/skill, model (via 011's gateway), and request
   content.
2. **Given** a run in progress, **When** the member views its timeline, **Then** they see each Step
   as it completes, with generated artifacts and any tool/provider usage (011's `AiUsageRecord`,
   linked via the structural `run_id` hook 011 already defines).
3. **Given** a completed run, **When** viewed later, **Then** the full timeline (request, agent/
   skill/model, context summary, artifacts, cost estimate, final outcome) remains inspectable,
   unchanged from what occurred (backlog acceptance baseline, PRD §15's inspection list).
4. **Given** a run's output, **When** displayed anywhere in the product, **Then** it is clearly
   presented as advisory content — never as an action already taken on the user's domain data
   (Clarifications decision: this feature has no write actions at all).
5. **Given** a user without access to the run's Project, **When** they attempt to view it, **Then**
   the system denies access, non-enumerating.

---

### User Story 3 - Orchestrator suggests delegation to a specialized agent (Priority: P2)

When a member starts a run against the Agenith Orchestrator, it may suggest (not silently perform)
delegating part of the request to a specialized agent (e.g., routing a security-flavored question
to the Security Reviewer agent); the member sees this as part of the run's visible steps, not as a
hidden internal action.

**Why this priority**: Second priority — orchestration is a refinement of the core single-agent run
capability (Story 2); a working product does not require delegation on day one, but Story 2 alone
does not fulfill PRD §13's Orchestrator description.

**Independent Test**: Can be fully tested by starting an Orchestrator run with a request suited to a
specialized agent, confirming the delegation suggestion appears as a visible Step, and confirming
the Orchestrator itself never gains permissions the requesting member didn't already have.

**Acceptance Scenarios**:

1. **Given** a run started against the Orchestrator, **When** it determines a specialized agent is a
   better fit, **Then** the delegation is recorded as a visible Step in the run's timeline, not a
   silent internal call.
2. **Given** an Orchestrator-delegated sub-step to a specialized agent, **When** it executes,
   **Then** it operates strictly within the permissions of the original requesting member and
   Project context — the Orchestrator confers no additional access (PRD §13, Constitution II).
3. **Given** a specialized agent is not enabled for the Project (Story 1), **When** the Orchestrator
   would otherwise delegate to it, **Then** delegation to that agent is unavailable — enablement
   status is respected even for Orchestrator-suggested delegation.

---

### User Story 4 - Agent run reads Project memory without cross-project leakage (Priority: P3)

An agent run reads relevant per-project memory (e.g., prior Ideas, recent Task context) to inform
its output, but never reads another Project's memory without the explicit, logged authorization
this feature does not itself grant (that mechanism is 014's full scope; this feature only needs the
isolation default to hold).

**Why this priority**: Lowest priority — this is a data-access default that must hold correctly, but
it does not gate the basic enable/run/inspect flow (Stories 1-2) becoming usable; it is a safety
property layered on top.

**Independent Test**: Can be fully tested by starting a run in one Project, confirming its context
summary only ever includes that Project's memory, and confirming a run cannot be manipulated (e.g.,
via a crafted request) into surfacing another Project's data.

**Acceptance Scenarios**:

1. **Given** a run started in Project A, **When** it reads memory to build context, **Then** only
   Project A's memory is included — Project B's data is never read, by default (PRD §16, "Project
   memory is isolated by default").
2. **Given** a run's context summary (User Story 2 scenario 2/3), **When** a member inspects it,
   **Then** they can see, at a high level, what memory was actually used — not just the final
   output (PRD §15's "what context was used at a high level").
3. **Given** this feature builds no cross-project authorization mechanism, **When** any request
   implies wanting cross-project context, **Then** the run simply does not have access to it — this
   feature has no path that could grant it (014's future scope), so there is nothing to deny; the
   isolation is structural, not policy-checked.

---

### Edge Cases

- What happens when a run's underlying gateway invocation (011) fails or is rejected (e.g., model
  became ineligible mid-run)? The Step reflecting that sub-action MUST record the failure, and the
  overall AgentRun's status MUST reflect partial/failed completion — never silently presented as a
  fully successful run when a step failed.
- What happens when an agent is disabled while a run against it is already in progress? The
  in-progress run MUST be allowed to complete or fail on its own terms (Story 1 scenario 2) — disabling
  does not abort in-flight runs, only prevents new ones from starting.
- What happens when a user attempts to start a run against an agent not enabled for their Project?
  The system MUST reject it (mirrors Story 1 scenario 1's enablement gate).
- What happens when the Orchestrator's suggested delegation target agent doesn't exist in the fixed
  catalog at all (e.g., a future-only agent name)? Not applicable — the Orchestrator can only
  delegate to agents that exist in the same fixed built-in catalog this feature defines; there is no
  path to reference a nonexistent agent.
- What happens if an agent's output could be mistaken for an already-applied action (e.g., a
  Task-Writing-Assistant's suggested Task text)? The system MUST present all agent output as a
  discrete artifact requiring separate, explicit human action to apply anywhere (Clarifications
  decision — this feature has no write path, so "applying" an artifact, if ever built, is
  necessarily a different feature's explicit action, not something 012 does automatically).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a fixed, versioned catalog of the 11 built-in agents named in
  PRD §13 (Agenith Orchestrator, Idea Analyst, Product Analyst, Project Planner, Solution Architect,
  Specification Reviewer, Task Writing Assistant, GitHub Assistant, Quality Reviewer, Security
  Reviewer, Documentation Agent), each with one or more versioned skills.
- **FR-002**: The system MUST NOT provide any mechanism for an end user to create, upload, or
  register a new agent or skill outside this fixed catalog (Constitution IX, User Story 1 scenario
  3).
- **FR-003**: The system MUST allow an authorized member to enable or disable a catalog agent/skill
  for their Project, within permitted scope (mirroring 004/010's role-gated configuration pattern).
- **FR-004**: A run MUST only be startable against an agent/skill currently enabled for the Project
  it runs in (Edge Cases).
- **FR-005**: Disabling an agent MUST NOT affect any run already in progress or completed against it
  (Edge Cases) — enablement only gates the start of new runs.
- **FR-006**: The system MUST create an `AgentRun` for every started run, recording the requesting
  user, agent/skill, model (via 011), request content, and Project context.
- **FR-007**: The system MUST record each discrete unit of a run's execution as a `Step`, visible in
  the run's timeline as it happens, including any Orchestrator delegation to a specialized agent
  (User Story 3 scenario 1) — delegation is never a hidden internal call.
- **FR-008**: The system MUST record artifacts generated during a run, associated with the `Step`
  that produced them and the overall `AgentRun`.
- **FR-009**: The system MUST link a run's gateway invocations to 011's `AiUsageRecord` via the
  `run_id` structural hook 011 already defines, so token/cost usage is inspectable per PRD §15.
- **FR-010**: The system MUST allow any authorized Project member (not only the run's original
  requester) to inspect a run's full timeline — request, agent/skill/model, context summary,
  artifacts, cost estimate, and final outcome — both during execution and after completion (backlog
  acceptance baseline, PRD §15).
- **FR-011**: The system MUST NOT reveal a run's existence or content to a user without valid
  Project access, consistent with the non-enumeration discipline established in 002-011 (User Story
  2 scenario 5).
- **FR-012**: An Orchestrator run's delegated sub-steps MUST execute strictly within the permissions
  of the original requesting member and Project context — delegation MUST NOT grant any additional
  access (PRD §13, User Story 3 scenario 2).
- **FR-013**: An Orchestrator MUST NOT delegate to an agent that is not enabled for the current
  Project (User Story 3 scenario 3).
- **FR-014**: This feature's agents MUST operate strictly within the READ and GENERATE risk classes
  (PRD §14) — no run in this feature may perform an INTERNAL_WRITE, EXTERNAL_WRITE, DESTRUCTIVE, or
  SECURITY_SENSITIVE action against any domain entity (Clarifications decision, human-confirmed).
  This restriction is enforced structurally (no write capability exists in this feature's own
  application layer), not by a policy check that could be misconfigured.
- **FR-015**: All agent-generated output MUST be presented as advisory content requiring a separate,
  explicit human action to have any effect elsewhere in the product — this feature provides no
  mechanism to automatically apply a run's output to any domain entity (Constitution II/III, Edge
  Cases).
- **FR-016**: A run's context-building MUST read only the Project it runs in — the system MUST NOT
  provide any mechanism in this feature for a run to read another Project's memory (PRD §16, User
  Story 4 scenario 1/3, isolation is structural — no cross-project read path exists to authorize).
- **FR-017**: A run's context summary (what memory/data was used to build its input) MUST be visible
  to an authorized inspector, not only the final output (User Story 4 scenario 2, PRD §15).
- **FR-018**: The system MUST record an auditable entry for every run start, agent/skill
  enable/disable action (Constitution XII), consistent with the audit-trail precedent established
  across 003-011.

### Key Entities

- **Agent**: A fixed, versioned, built-in catalog entry (11 named per FR-001). Has one or more
  Skills. Not user-creatable (FR-002).
- **Skill**: A versioned capability belonging to exactly one Agent. Governed by a risk class (this
  feature only ever assigns READ/GENERATE, FR-014).
- **AgentEnablement**: Belongs to exactly one Project (or Workspace/Organization, per permitted
  scope — plan-level detail). References an Agent/Skill. Has enabled/disabled state.
- **AgentRun**: Belongs to exactly one Project. References the requesting User, Agent/Skill, and
  (via 011) the model used. Has request content, status (in-progress/completed/failed/partial),
  final outcome summary, and timestamps.
- **Step**: Belongs to exactly one AgentRun. Ordered. Records what happened (including delegation,
  FR-007), status, and links to any Artifact produced.
- **Artifact**: Belongs to exactly one Step (and transitively, one AgentRun). Content is advisory
  output only (FR-015) — no Artifact type in this feature has an "apply" action.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero runs in this feature perform any INTERNAL_WRITE/EXTERNAL_WRITE/DESTRUCTIVE/
  SECURITY_SENSITIVE action, verified by the complete absence of any write-capable application-layer
  function in the `agents` module (FR-014), not merely a passing test.
- **SC-002**: 100% of started runs produce an inspectable timeline (steps, artifacts, usage, outcome)
  visible to any authorized Project member, verified by a representative test suite (SC-002 mirrors
  the backlog's "runs are inspectable end-to-end" baseline).
- **SC-003**: Zero runs read memory from a Project other than the one they run in, verified by a
  representative test suite with multi-Project fixtures (FR-016).
- **SC-004**: 100% of agent/skill enable-disable actions and run starts produce a corresponding audit
  entry, verified by a representative test suite (FR-018).
- **SC-005**: 100% of Project-scoped run/enablement read/write requests are authorized server-side,
  non-enumerating where Project access is not established, verified by a representative test suite.

## Assumptions

- The "permitted scopes" for agent/skill enablement (backlog: "enable/configure agents and skills
  within permitted scopes") default to the standard Project-role-gated pattern already established
  by 004/010, not a new authorization tier — a plan-level mapping, not a new RBAC decision.
- This feature builds no UI/mechanism for a human to "apply" an agent-generated artifact to a domain
  entity (e.g., turning a Task Writing Assistant's suggestion into an actual Task) — that action, if
  built, belongs to whichever feature owns the target entity and would itself require the same
  human-approval discipline as any other write, likely intersecting with 013's future approval
  engine. This feature stops at "the suggestion is visible and inspectable."
- Skill risk classification (FR-014) is fixed at READ/GENERATE for every skill in this feature's
  scope — no skill in the 11-agent catalog is assigned a higher risk class here, even if PRD §13's
  longer-term vision implies some skills will eventually need INTERNAL_WRITE (e.g., a
  GitHub-Assistant action) — that activation is explicitly deferred to whenever 013 exists to gate
  it (human-confirmed scope decision). Assigning any skill a risk class above GENERATE is explicitly
  a future spec-level decision requiring its own clarify/human-approval pass when 013 exists — it
  MUST NOT be introduced later as a silent reinterpretation of this feature's FR-014 or as an
  unreviewed catalog/config change.
- Per-project memory read hooks (User Story 4) are a minimal "read this Project's existing
  Idea/Task/Board content as context" capability, not the full session/workspace-shared/agent-
  operational memory model PRD §16 describes — that full model is 014's scope; this feature commits
  only to the isolation default holding for whatever minimal reads it does perform.
- This feature builds on 006/011's patterns as provisional dependencies (both prepared this session
  pending human review) — if human review of either materially changes the Idea data shape or the
  gateway's `run_id` hook, this feature requires revalidation.
