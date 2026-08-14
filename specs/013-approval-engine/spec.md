# Feature Specification: Approval Engine

**Feature Branch**: `013-approval-engine`

**Created**: 2026-08-14

**Status**: Draft

## Clarifications

### Session 2026-08-14

- Q: FR-008's self-approval prohibition can deadlock if a Project's only eligible approver (its one PROJECT_MANAGER, no `approver`-flagged members) is also the action's initiating actor — 004's last-owner-guard protects Organization OWNER only, not Project PROJECT_MANAGER, so a Project can legitimately have exactly one. How should this deadlock resolve? → A: Escalate to the parent Workspace's OWNER/ADMIN; if none exists there either, escalate to the Organization OWNER. Mirrors the existing tenancy hierarchy's escalation shape (003/004) rather than inventing a new mechanism (human-confirmed via AskUserQuestion, a genuinely new decision — this gap was caught by this feature's own quality checklist, not present in any prior source).

**Input**: User description: "Implement risk-aware automatic, supervised and human-required
approval policies for agent/tool actions. Sources: PRD §14 (Approval engine — autonomy levels
READ_ONLY/AUTO/SUPERVISED/HUMAN_REQUIRED; action risk classes READ/GENERATE/INTERNAL_WRITE/
EXTERNAL_WRITE/DESTRUCTIVE/SECURITY_SENSITIVE; data model supports N approvals, first product
version requires one qualified human approval unless a policy explicitly says otherwise), §7 (RBAC
— APPROVER is a capability assignable through policy/role, not a standalone role; 004 already added
`ProjectMembership.approver` boolean specifically anticipating this feature), §15 (Agent Runs —
AgentRun tracks whether approval was required, PRD's inspection list includes approval status),
Constitution II (humans own decisions), III (human-in-the-loop is a domain primitive), XI (security
by default), XII (auditability). In scope: autonomy levels READ_ONLY/AUTO/SUPERVISED/
HUMAN_REQUIRED, action risk classes (all 6 per PRD §14), approval request lifecycle, eligible
approver resolution by RBAC (PROJECT_MANAGER + `ProjectMembership.approver`-flagged members, per
004's data-model.md's explicit anticipation of this feature), single human approval in first
release with a schema supporting N approvals without redesign, approve/reject with rationale, run
continuation/cancellation hooks. Out of scope: complex quorum UI, production deployment approvals,
external workflow engines. Dependencies: 012-agents-skills-runs, 004-rbac-membership-invitations
(both prepared this session, provisional pending human review). This feature is what 012's FR-014
explicitly deferred — it is the mechanism that would allow a future skill to be assigned a risk
class above GENERATE, but assigning any actual skill that class remains a separate, later decision
(012's Assumptions) not made by this feature itself; 013 builds the policy/approval machinery only."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Administrator configures an autonomy policy for a risk class (Priority: P1)

An authorized Project (or Workspace/Organization, per permitted scope) administrator sets the
autonomy level (READ_ONLY/AUTO/SUPERVISED/HUMAN_REQUIRED) that applies to actions of a given risk
class (READ/GENERATE/INTERNAL_WRITE/EXTERNAL_WRITE/DESTRUCTIVE/SECURITY_SENSITIVE) within their
scope.

**Why this priority**: Nothing else in this feature has meaning without a policy existing to
resolve against — approval requests, approver resolution, and run hooks all depend on a
configured (or defaulted) policy.

**Independent Test**: Can be fully tested by an administrator setting a policy for a risk class,
confirming it's stored, and confirming a different, unset risk class falls back to the safe default
(Story 1 scenario 3).

**Acceptance Scenarios**:

1. **Given** an authorized administrator, **When** they set autonomy level `SUPERVISED` for risk
   class `INTERNAL_WRITE` in their Project, **Then** the policy is stored and applies to subsequent
   actions of that class in that Project.
2. **Given** a DESTRUCTIVE or SECURITY_SENSITIVE risk class, **When** an administrator attempts to
   set its autonomy level to `AUTO`, **Then** the system rejects it — these two risk classes MUST
   always require at least `HUMAN_REQUIRED` (backlog acceptance baseline "external/destructive
   actions cannot bypass policy"; this is a hard floor, not administrator-configurable away).
3. **Given** a risk class with no explicit policy configured for a scope, **When** an action of that
   class is evaluated, **Then** the system applies a safe default (`HUMAN_REQUIRED` for
   INTERNAL_WRITE/EXTERNAL_WRITE/DESTRUCTIVE/SECURITY_SENSITIVE, `AUTO` for READ/GENERATE — matching
   012's existing structural boundary, where READ/GENERATE already require no approval today)
   rather than an undefined or permissive fallback (Constitution XI, fail-closed).
4. **Given** a non-administrator user, **When** they attempt to configure a policy, **Then** the
   system denies the action.

---

### User Story 2 - An action creates an approval request per resolved policy (Priority: P1)

When a future feature (e.g., a later-added agent skill above GENERATE risk, or an EXTERNAL_WRITE
integration action) invokes this engine to check whether it may proceed, the engine resolves the
applicable policy and either allows the action immediately (AUTO), allows it while logging for
review (SUPERVISED), or creates an `ApprovalRequest` and blocks continuation until decided
(HUMAN_REQUIRED).

**Why this priority**: Equal priority to Story 1 — a configured policy that isn't actually consulted
before an action proceeds provides no real governance; this is the engine's core enforcement
behavior.

**Independent Test**: Can be fully tested by invoking the engine's policy-check function against
each autonomy level and confirming the corresponding behavior (proceed / proceed-and-log / block-
and-create-request).

**Acceptance Scenarios**:

1. **Given** a resolved policy of `AUTO` for an action's risk class, **When** the engine is
   consulted, **Then** it returns "proceed" immediately, no `ApprovalRequest` created.
2. **Given** a resolved policy of `SUPERVISED`, **When** consulted, **Then** it returns "proceed"
   but records an inspectable log entry marking the action as supervised-autonomous (distinct from
   AUTO's silence and from HUMAN_REQUIRED's block).
3. **Given** a resolved policy of `HUMAN_REQUIRED`, **When** consulted, **Then** it creates an
   `ApprovalRequest` in `pending` state and returns "blocked" — the calling action MUST NOT proceed
   until the request is approved.
4. **Given** a resolved policy of `READ_ONLY`, **When** consulted for any action beyond a pure read,
   **Then** it returns "blocked" unconditionally — READ_ONLY is a hard ceiling, not an approval
   workflow (no `ApprovalRequest` is created for a READ_ONLY-blocked action, since no amount of
   approval changes a READ_ONLY policy's outcome; this differs from HUMAN_REQUIRED, which is
   approvable).

---

### User Story 3 - Eligible approver reviews and decides a pending request (Priority: P1)

An eligible approver (PROJECT_MANAGER, or a member with the `approver` capability flag, per 004's
RBAC) reviews a pending `ApprovalRequest`'s context (what action, what risk class, what run/agent
initiated it) and approves or rejects it with a rationale.

**Why this priority**: Equal priority to Stories 1-2 — a blocked HUMAN_REQUIRED action with no way
to actually resolve it is a dead end, not a governance mechanism; this is the human half of
"human-in-the-loop."

**Independent Test**: Can be fully tested by creating a pending request (Story 2 scenario 3), having
an eligible approver approve it with a rationale, and confirming the blocked action's caller is
notified it may now proceed.

**Acceptance Scenarios**:

1. **Given** a pending `ApprovalRequest`, **When** an eligible approver (PROJECT_MANAGER or
   `approver`-flagged member, per 004) approves it with a rationale, **Then** the request moves to
   `approved`, and the blocked action's caller is signaled it may proceed.
2. **Given** a pending request, **When** an eligible approver rejects it with a rationale, **Then**
   the request moves to `rejected`, and the blocked action's caller is signaled it must not proceed
   (cancellation, not a retry).
3. **Given** the first product version's single-approval requirement (PRD §14), **When** any one
   eligible approver decides, **Then** that decision is final for the request — no additional
   approver's concurring decision is required (mirrors 004's existing "any one PROJECT_MANAGER's
   decision is final" precedent for invitations).
4. **Given** a user who is neither PROJECT_MANAGER nor `approver`-flagged, **When** they attempt to
   approve/reject a request, **Then** the system denies the action.
5. **Given** an approval/rejection decision, **When** recorded, **Then** it is auditable (actor,
   decision, rationale, timestamp) — never silently applied (backlog acceptance baseline "human
   approval is explicit and auditable").

---

### User Story 4 - Data model supports future N-approval quorum without redesign (Priority: P3)

Although the first product version requires only one qualified approval, the underlying schema is
structured so a future feature could require multiple approvals for a given request without a
breaking schema migration.

**Why this priority**: Lowest priority — this is a forward-compatibility property of the data model,
not a user-facing behavior; the single-approval flow (Story 3) is fully functional without it, and
this story only needs to prove the schema doesn't block a future extension, not build the
extension itself (explicit non-goal: "complex quorum UI").

**Independent Test**: Can be verified by inspecting the data model — an `ApprovalDecision` table
keyed by `(request_id, approver_id)` rather than a single `approved_by` column on `ApprovalRequest`
proves multiple decisions could be recorded against one request without a schema change.

**Acceptance Scenarios**:

1. **Given** the data model, **When** reviewed, **Then** an `ApprovalRequest` can have zero, one, or
   (structurally, even though this feature only ever creates exactly one in practice) multiple
   associated `ApprovalDecision` records without any schema change being required to add a second.
2. **Given** this feature's actual runtime behavior, **When** a request is created, **Then** it is
   resolved (approved or rejected) as final by exactly the first qualifying decision recorded — this
   feature does not implement quorum-counting logic, only a schema that would not block adding it
   later (backlog non-goal: "complex quorum UI").

---

### Edge Cases

- What happens when the eligible approver who would decide a request is the same person whose
  action created it (self-approval)? The system MUST reject self-approval — the actor who initiated
  the AI-driven action MUST NOT be the same actor who approves it, preserving the human-in-the-loop
  guarantee's independence (Constitution III); this applies even if that person also holds
  PROJECT_MANAGER/`approver` status.
- What happens when the last eligible approver for a Project loses their PROJECT_MANAGER role and
  `approver` flag (e.g., via 004's role-change mechanism) while a request is still pending? 004's
  last-owner-guard protects Organization OWNER specifically, not Project PROJECT_MANAGER — a Project
  CAN legitimately end up with zero eligible approvers, or with exactly one who is disqualified by
  self-approval (FR-008). The request remains pending and inspectable, and escalates per the
  deadlock-resolution rule below rather than being silently stuck.
- What happens when a Project's only eligible approver is also the action's initiating actor (a
  self-approval deadlock, FR-008)? The request MUST escalate to the parent Workspace's OWNER/ADMIN;
  if the Workspace has no eligible OWNER/ADMIN either, it escalates to the Organization OWNER
  (human-confirmed, mirrors 003/004's existing tenancy escalation shape rather than a new mechanism).
  This escalation is evaluated at decision-attempt time, not request-creation time — the request is
  still created scoped to the Project (FR-006), and escalated eligibility is computed when resolving
  who may decide it.
- What happens when a HUMAN_REQUIRED action's calling run is itself cancelled/abandoned before a
  pending request is decided? The request MUST transition to a terminal `cancelled` state, not
  remain pending indefinitely (Run continuation/cancellation hooks, backlog in-scope item).
- What happens when the policy for a risk class changes while a request is already pending under the
  old policy? The pending request continues under the policy that created it — a policy change is
  not retroactively applied to in-flight requests (consistent with 011's pricing-metadata
  non-retroactivity precedent applied to a different concern).
- What happens when a SUPERVISED action's "inspectable log entry" (User Story 2 scenario 2) needs
  after-the-fact escalation (a human reviewing a log wants to flag it)? Out of scope for this
  feature — SUPERVISED means the action already proceeded; any after-the-fact response is a
  separate, future concern (not blocking, not this feature's schema to design).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST support four autonomy levels (READ_ONLY, AUTO, SUPERVISED,
  HUMAN_REQUIRED) and six action risk classes (READ, GENERATE, INTERNAL_WRITE, EXTERNAL_WRITE,
  DESTRUCTIVE, SECURITY_SENSITIVE), per PRD §14.
- **FR-002**: The system MUST allow an authorized administrator to set the autonomy level applied to
  a risk class within their permitted scope (Project/Workspace/Organization).
- **FR-003**: DESTRUCTIVE and SECURITY_SENSITIVE risk classes MUST always resolve to at least
  HUMAN_REQUIRED — no administrator configuration MAY set them to AUTO or SUPERVISED (User Story 1
  scenario 2, backlog acceptance baseline).
- **FR-004**: When no explicit policy is configured for a risk class in a scope, the system MUST
  apply a fail-closed default: AUTO for READ/GENERATE, HUMAN_REQUIRED for
  INTERNAL_WRITE/EXTERNAL_WRITE/DESTRUCTIVE/SECURITY_SENSITIVE (User Story 1 scenario 3,
  Constitution XI).
- **FR-005**: The system MUST provide a policy-check function that any calling feature invokes
  before performing a risk-classified action, returning one of: proceed (AUTO), proceed-with-log
  (SUPERVISED), blocked-pending-approval (HUMAN_REQUIRED, creates an `ApprovalRequest`), or
  blocked-unconditionally (READ_ONLY, no request created) (User Story 2).
- **FR-006**: A HUMAN_REQUIRED policy resolution MUST create an `ApprovalRequest` capturing the
  action's risk class, initiating run/agent context, and requesting actor, in `pending` state, and
  MUST block the calling action's continuation until the request reaches a terminal state (User
  Story 2 scenario 3).
- **FR-007**: The eligible approvers for a pending request MUST be resolved as: the Project's
  PROJECT_MANAGER(s), plus any Project member with `ProjectMembership.approver = true` (004's
  existing RBAC data, reused as-is per 004's data-model.md explicit anticipation of this feature) —
  no new RBAC role or flag is introduced. When this resolution, after excluding the initiating actor
  (FR-008), yields zero eligible approvers, the system MUST escalate eligibility to the parent
  Workspace's OWNER/ADMIN, and if none exists there, to the Organization OWNER (Edge Cases,
  human-confirmed deadlock-resolution decision).
- **FR-008**: The system MUST reject a decision where the deciding user is the same actor who
  initiated the action the request concerns (self-approval prohibition, Edge Cases).
- **FR-009**: The first product version MUST require exactly one qualifying approval/rejection
  decision to reach a terminal state, while the underlying schema MUST support additional
  `ApprovalDecision` records against the same request without a breaking migration (User Story 4,
  PRD §14, backlog acceptance baseline "schema supports future multi-approval without migration
  redesign").
- **FR-010**: An approve or reject decision MUST require a rationale (free text, non-empty) and MUST
  be recorded auditably (actor, decision, rationale, timestamp) (User Story 3 scenario 5,
  Constitution XII).
- **FR-011**: Upon a request reaching `approved`, the system MUST signal the blocked calling action
  that it may proceed; upon `rejected`, MUST signal that it must not proceed (User Story 3 scenarios
  1-2) — this feature provides the signal/hook; actually resuming a specific action's execution
  logic belongs to whichever feature owns that action (e.g., 012's future higher-risk skills).
- **FR-012**: When a request's originating run/action is cancelled before a decision is reached, the
  request MUST transition to a terminal `cancelled` state, never left indefinitely pending (Edge
  Cases, backlog in-scope "run continuation/cancellation hooks").
- **FR-013**: A policy change MUST NOT retroactively alter the resolution of a request already
  created under the previous policy (Edge Cases).
- **FR-014**: The system MUST NOT reveal a pending/decided request's existence or content to a user
  without valid Project access, consistent with the non-enumeration discipline established in
  002-012.
- **FR-015**: This feature MUST NOT itself assign any actual skill or action a risk class above
  GENERATE — it builds the policy/approval machinery only; deciding that a specific action becomes
  INTERNAL_WRITE-or-above eligible remains a separate, later decision for whichever feature owns
  that action (012's Assumptions, carried forward here).

### Key Entities

- **ApprovalPolicy**: Belongs to a scope (Project, or Workspace/Organization per permitted scope).
  References a risk class. Has an autonomy level (FR-003's floor enforced at write time, not just
  read time).
- **ApprovalRequest**: References the risk-classified action's context (run/agent, per 012's
  structural hooks — this feature is the first to actually populate a run's approval-related
  fields), the requesting actor, and status (`pending`/`approved`/`rejected`/`cancelled`).
- **ApprovalDecision**: References exactly one `ApprovalRequest` and one deciding approver. Has
  decision (approve/reject), rationale, timestamp. Multiple rows per request are schema-valid
  (FR-009) even though this feature's runtime logic only ever needs the first to finalize a
  decision.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero DESTRUCTIVE or SECURITY_SENSITIVE actions can be configured to bypass
  HUMAN_REQUIRED, verified by a representative test suite attempting to configure AUTO/SUPERVISED
  against those classes (FR-003).
- **SC-002**: 100% of HUMAN_REQUIRED-resolved actions are blocked until a terminal decision is
  reached, verified by a representative test suite (FR-006).
- **SC-003**: Zero self-approval decisions succeed, verified by a representative negative-path test
  (FR-008).
- **SC-004**: 100% of approve/reject decisions carry a non-empty rationale and produce a
  corresponding audit entry, verified by a representative test suite (FR-010).
- **SC-005**: 100% of Project-scoped policy/request read/write requests are authorized server-side,
  non-enumerating where Project access is not established, verified by a representative test suite
  (FR-014).

## Assumptions

- "Administrator" for policy configuration (User Story 1) follows the same permitted-scope pattern
  established by 010's Organization-OWNER-scoped credential/catalog management and 012's Project-
  role-gated agent enablement — a plan-level mapping onto 004's existing roles, not a new RBAC
  decision, since PRD §14 does not specify a distinct policy-administrator role.
- This feature builds the policy/approval machinery but has no actual caller performing a
  HUMAN_REQUIRED-eligible action yet, since 012 deliberately assigned no skill above GENERATE risk
  (012's Assumptions/FR-014/FR-015 here) — this feature's own tests exercise the policy-check
  function and approval lifecycle directly (mirroring 011's "minimal internal trigger" precedent for
  a similarly forward-built capability), not through a real end-to-end agent action.
- This feature builds on 004/012's patterns as provisional dependencies (both prepared this session
  pending human review) — if human review of either materially changes the `approver` flag's shape
  or the AgentRun/Step model, this feature requires revalidation.
- SUPERVISED's "inspectable log entry" (FR-005) reuses the same audit-trail mechanism as
  HUMAN_REQUIRED decisions (FR-010) rather than a separate logging system — one auditability
  mechanism for this feature's entire policy-resolution surface, not two.
