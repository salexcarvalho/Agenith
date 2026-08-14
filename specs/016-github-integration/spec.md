# Feature Specification: GitHub Integration

**Feature Branch**: `016-github-integration`

**Created**: 2026-08-14

**Status**: Draft

## Clarifications

### Session 2026-08-14

- Q: GitHub API calls (issue creation) need resilience per the acceptance baseline "GitHub outage does not corrupt Agenith state" — should this be synchronous (like 011's AI gateway) or does this feature need to build the first real background job processor, since `agenith-worker` is still an empty placeholder? → A: Synchronous, same pattern as 011's gateway — bounded timeout/retry via `httpx`, no new job-queue dependency. "Outage does not corrupt state" is satisfied by the request failing cleanly with Agenith's own state remaining valid, not by async resilience (human-confirmed via AskUserQuestion, since standing up the worker's first real job-processing capability would be substantially larger scope than this feature's backlog brief implies).

**Input**: User description: "Connect project repositories and support human-controlled GitHub
issue drafting, creation and linking. Sources: PRD §19 (GitHub integration — first external
engineering integration; connect GitHub account/organization/repository, link Project to
repository/repositories, prepare issue title/body using AI assistance, create GitHub Issue only
after user action/approval policy, store external ID/URL/status/sync metadata, display integration
status, later add inbound sync/PR/deployment context — future scope; initial source of truth is
Agenith Task, GitHub Issue is the integration target; future adapters Azure DevOps/Jira/GitLab),
Constitution II (humans own decisions), III (human-in-the-loop), VII (domain rules don't depend on
vendors — adapter-based), XI (security by default), XII (auditability). In scope: GitHub connection/
configuration, repository selection per Project, issue draft from Agenith content (via 012's agent
infrastructure, GENERATE risk class), create issue after required approval (013's EXTERNAL_WRITE
risk class — this is the first genuinely external-facing write gated by 013), link Agenith task/
idea to external issue (extends 007's `TaskGithubRef` structural hook, built specifically
anticipating this feature per 007's data-model.md), store external id/url/sync metadata, read basic
issue state for display, Agenith remains source of truth initially. Out of scope: bidirectional
conflict resolution, PR/merge automation, remote code execution. Dependencies:
013-approval-engine, 015-speckit-product-integration (both prepared this session, provisional
pending human review). Lives in the `integrations` backend module (already named in
ARCHITECTURE.md, reserved for external vendor connectors — confirmed during 015's module-scoping
decision this session). GitHub API calls are synchronous (011's gateway pattern), not routed
through the still-placeholder `agenith-worker` job processor (human-confirmed via AskUserQuestion,
since building the worker's first real job-processing capability is out of this feature's scope)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner connects a GitHub account and selects repositories (Priority: P1)

An Organization OWNER (mirroring 010's administrator-scope precedent) connects a GitHub
account/organization credential, and an authorized Project member links their Project to one or
more repositories from that connection.

**Why this priority**: Nothing else in this feature has meaning without a GitHub connection and a
Project-to-repository link existing first.

**Independent Test**: Can be fully tested by an Organization OWNER connecting a GitHub credential,
confirming it's stored (masked, per 010's credential-exposure precedent), and a Project member
linking their Project to a repository from that connection.

**Acceptance Scenarios**:

1. **Given** an Organization OWNER, **When** they connect a GitHub account/organization credential
   (a personal access token or equivalent), **Then** the credential is stored encrypted (010's
   `AiProviderCredential` pattern, reused for a different external vendor) and never returned raw in
   any response (backlog acceptance baseline "external identifiers are durable and auditable" — this
   scenario covers the credential half of that, not yet the issue-id half).
2. **Given** a connected GitHub account, **When** an authorized Project member selects one or more
   repositories to link to their Project, **Then** the link is stored and the repository becomes
   eligible as an issue-creation target for that Project.
3. **Given** a non-Organization-OWNER, **When** they attempt to connect a GitHub credential,
   **Then** the system denies the action (mirrors 010's FR-005 credential-configuration restriction).
4. **Given** a Project not linked to any repository, **When** a member attempts to draft or create an
   issue, **Then** the system rejects it — no issue-creation target exists.

---

### User Story 2 - Authorized member drafts an issue from Agenith content with AI assistance (Priority: P2)

An authorized Project member selects a Task or Idea and requests AI assistance (012, GENERATE risk
class) to draft a GitHub issue's title/body from that content, reviewing and editing the draft
before deciding whether to proceed to creation.

**Why this priority**: Second priority — drafting assistance improves quality but the feature's core
value (linking Agenith content to a real external issue) does not require AI involvement; a member
could write the title/body manually.

**Independent Test**: Can be fully tested by requesting drafting assistance from a Task's content,
confirming the suggested title/body is presented as editable, never auto-submitted.

**Acceptance Scenarios**:

1. **Given** a Task or Idea, **When** a member requests issue-draft assistance, **Then** an agent
   run (012) executes at GENERATE risk class, producing a suggested title/body.
2. **Given** a suggested draft, **When** displayed, **Then** the member can freely edit it before any
   creation attempt — the draft is a starting point, never submitted automatically (Constitution
   II/III, mirrors 015's FR-005 explicit-acceptance pattern).
3. **Given** a failed/unavailable drafting-assistance request, **When** it occurs, **Then** the
   member can still manually author a title/body and proceed to issue creation (mirrors 015's FR-006
   resilience pattern).

---

### User Story 3 - Authorized member creates a GitHub issue after required approval (Priority: P1)

An authorized member submits a drafted issue (title/body, linked to a Task or Idea) for creation;
the system consults 013's approval engine at the EXTERNAL_WRITE risk class before actually calling
GitHub's API, and only creates the issue once approved.

**Why this priority**: Equal priority to Story 1 — issue creation is the feature's central external
side effect, and the backlog's core acceptance baseline ("no external issue is created without
applicable approval") makes this the feature's central safety property, not an optional refinement.

**Independent Test**: Can be fully tested by submitting a drafted issue, confirming it's blocked
pending approval (013's EXTERNAL_WRITE resolution — HUMAN_REQUIRED by default per 013's FR-004,
and never configurable below HUMAN_REQUIRED for DESTRUCTIVE/SECURITY_SENSITIVE, though
EXTERNAL_WRITE itself MAY be configured to AUTO/SUPERVISED per 013's own policy model — this
feature does not add its own additional floor beyond what 013 already enforces), approving it, and
confirming the issue is created on GitHub with its external id/url stored and linked.

**Acceptance Scenarios**:

1. **Given** a drafted issue ready for creation, **When** a member submits it, **Then** the system
   consults 013's `check_policy()` for the EXTERNAL_WRITE risk class before any GitHub API call is
   made (backlog acceptance baseline "no external issue is created without applicable approval").
2. **Given** an approved creation request, **When** processed, **Then** the system calls GitHub's
   API to create the issue, and on success stores the external id/URL, linking it to the originating
   Task/Idea via 007's `TaskGithubRef` (or an Idea-equivalent extension, per scope).
3. **Given** a rejected creation request, **When** processed, **Then** no GitHub API call is made,
   and the draft remains available for revision and resubmission.
4. **Given** a GitHub API call that fails or times out (network/outage), **When** it occurs,
   **Then** the system records the failure without corrupting any Agenith state — no partial/
   orphaned link is created, and the member can retry (backlog acceptance baseline "GitHub outage
   does not corrupt Agenith state," human-confirmed synchronous-with-clean-failure model).
5. **Given** a successfully created issue's link, **When** displayed anywhere in Agenith, **Then**
   the UI clearly indicates Agenith is the source of truth and GitHub reflects, not overrides,
   Agenith's Task state (backlog acceptance baseline "user understands Agenith is source of truth").

---

### Edge Cases

- What happens when the same Task is submitted for issue creation twice (e.g., a double-click or
  retried request)? The system MUST prevent creating a duplicate GitHub issue for a Task that
  already has an active `TaskGithubRef` link — a second creation attempt against an already-linked
  Task MUST be rejected or redirected to the existing link, never silently creating a second issue.
- What happens when a linked repository is later removed from GitHub (deleted/renamed) after issues
  were already created against it? Out of scope for this feature's synchronous, initial-source-of-
  truth model — reading updated repository state or detecting renames is part of the explicitly
  deferred "inbound synchronization" (PRD §19, future scope), not this feature's create-and-link
  baseline.
- What happens when the GitHub credential (Story 1) is revoked/becomes invalid after repositories
  are already linked? Existing links remain readable (id/url/stored metadata), but new issue-
  creation attempts against that connection MUST fail cleanly (Story 3 scenario 4's clean-failure
  guarantee applies here too) — not silently succeed with a stale credential.
- What happens when a member without Project access attempts to view a Project's GitHub connection
  status or linked issues? The system MUST deny access, non-enumerating, consistent with 002-015.
- What happens when 013's policy for EXTERNAL_WRITE is configured to AUTO for a given scope (013
  permits this, unlike the DESTRUCTIVE/SECURITY_SENSITIVE hard floor)? Issue creation proceeds
  without a blocking `ApprovalRequest`, consistent with 013's own general design — this feature
  does not add a second, redundant approval requirement on top of 013's resolution (mirrors 015's
  Decision 1 principle of not duplicating 013's gate).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow an Organization OWNER to connect a GitHub account/organization
  credential, stored encrypted, reusing 010's credential-storage pattern (`cryptography`/Fernet, not
  a new mechanism).
- **FR-002**: The system MUST NOT return a raw GitHub credential value in any API response after
  initial connection — only masked/metadata representations (mirrors 010's FR-003).
- **FR-003**: The system MUST allow an authorized Project member to link their Project to one or
  more repositories available under a connected GitHub account.
- **FR-004**: Issue drafting/creation MUST be rejected for a Project with no linked repository
  (User Story 1 scenario 4).
- **FR-005**: The system MUST allow an authorized member to request AI-assisted drafting (012,
  GENERATE risk class only) of an issue title/body from a Task or Idea's content.
- **FR-006**: A drafted title/body MUST be freely editable by the member before any creation
  submission — never auto-submitted (User Story 2 scenario 2).
- **FR-007**: A failed/unavailable drafting-assistance request MUST NOT block the member's ability
  to manually author and submit a title/body (User Story 2 scenario 3).
- **FR-008**: Issue creation MUST consult 013's `check_policy()` at the EXTERNAL_WRITE risk class
  before any GitHub API call is made — this feature MUST NOT implement its own separate approval
  gate duplicating 013's (User Story 3 scenario 1, backlog acceptance baseline).
- **FR-009**: Upon approval (or an AUTO/SUPERVISED resolution per 013's own policy model, Edge
  Cases), the system MUST call the GitHub API to create the issue, and on success store the external
  id/URL/status, linked to the originating Task via 007's `TaskGithubRef` (extended, not replaced).
- **FR-010**: Upon rejection, the system MUST NOT call the GitHub API, and the draft MUST remain
  available for revision and resubmission (User Story 3 scenario 3).
- **FR-011**: A GitHub API call failure (timeout, network error, outage) MUST be handled with a
  bounded timeout/retry (mirroring 011's gateway pattern, human-confirmed synchronous model) and
  MUST leave Agenith's own Task/approval state uncorrupted — no partial or orphaned link record
  (User Story 3 scenario 4, backlog acceptance baseline).
- **FR-012**: The system MUST prevent creating a duplicate GitHub issue for a Task that already has
  a `TaskGithubRef` row with `external_id` populated (i.e., a previously successful creation, Edge
  Cases). A Task with no `TaskGithubRef` row at all — including after a prior failed attempt, since
  FR-011 guarantees a failed attempt writes no row — MUST be treated as eligible for a fresh
  creation attempt, not blocked as a false "duplicate."
- **FR-013**: Every displayed link between a Task and its GitHub issue MUST clearly indicate Agenith
  is the source of truth (backlog acceptance baseline, User Story 3 scenario 5) — this feature does
  not implement any mechanism for GitHub-side changes to override Agenith's Task state.
- **FR-014**: The system MUST allow reading and displaying the basic current state of a linked
  GitHub issue (e.g., open/closed) for informational display — this is a read, not a synchronization
  mechanism (PRD §19's explicit "later add inbound synchronization" deferral).
- **FR-015**: A revoked/invalid GitHub credential MUST cause new issue-creation attempts to fail
  cleanly, without corrupting existing stored links (Edge Cases).
- **FR-016**: The system MUST NOT reveal a Project's GitHub connection status, linked repositories,
  or issue links to a user without valid Project access, consistent with the non-enumeration
  discipline established in 002-015.
- **FR-017**: Every credential connect/revoke, repository link, and issue-creation action MUST be
  recorded in an auditable trail (Constitution XII, backlog acceptance baseline "external
  identifiers are durable and auditable").

### Key Entities

- **GithubConnection**: Belongs to exactly one Organization. Stores an encrypted credential (010's
  pattern), masked display, connected-by actor, timestamps.
- **GithubRepositoryLink**: Belongs to exactly one Project. References a `GithubConnection` and a
  repository identifier (owner/name). Has linked-by actor and timestamp.
- **TaskGithubRef** (extends 007's structural hook): Belongs to exactly one Task. Now populated with
  external issue id, URL, status, and a reference to the `ApprovalRequest` (013, denormalized) that
  authorized its creation — the first feature to actually populate this table, per 007's explicit
  anticipation.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Zero GitHub issues are created without a resolved 013 policy outcome (approved, or a
  non-HUMAN_REQUIRED AUTO/SUPERVISED resolution), verified by the complete absence of any
  issue-creation code path that bypasses `check_policy()` (FR-008) — a structural guarantee.
- **SC-002**: 100% of API responses involving a GitHub credential exclude the raw credential value,
  verified by a representative test suite (FR-002, mirrors 010's SC-001).
- **SC-003**: Zero duplicate GitHub issues are created for the same Task, verified by a
  representative negative-path test suite (FR-012).
- **SC-004**: 100% of GitHub API failures leave Agenith's Task/link state exactly as it was before
  the attempt (no partial records), verified by a representative test suite simulating failure
  (FR-011).
- **SC-005**: 100% of credential/link/creation actions produce a corresponding audit entry, verified
  by a representative test suite (FR-017).

## Assumptions

- This feature lives in the `integrations` backend module, already named in `ARCHITECTURE.md` and
  reserved for external vendor connectors (confirmed during 015's module-scoping decision this
  session) — no new module needed, unlike 015.
- GitHub API calls are synchronous, bounded-timeout/retry (011's pattern), not routed through
  `agenith-worker`'s still-placeholder job-processing capability (human-confirmed via
  AskUserQuestion) — building real async job processing is out of this feature's scope.
- "Organization OWNER" as the credential-connecting administrator mirrors 010's precedent exactly —
  a plan-level reuse, not a new RBAC decision.
- Issue creation is classified EXTERNAL_WRITE (013's risk class) since it is a genuinely
  external-facing write to a third-party system, distinct from 015's export (classified
  INTERNAL_WRITE, since that stays within Agenith).
- This feature builds on 013/015's patterns as provisional dependencies (both prepared this session
  pending human review) — if human review of either materially changes the approval engine's policy
  resolution or the SpecKit-export decoupling pattern, this feature requires revalidation. (015 is a
  listed dependency for its precedent of being 013's first real caller, not because this feature
  depends on 015's own data.)
- Idea-to-issue linking (backlog: "link Agenith task/idea to external issue") is scoped primarily
  around Task (007's `TaskGithubRef`, explicitly pre-built for this) — an equivalent Idea-side link
  is a straightforward analogous extension at plan time, not a distinct product decision, since 006
  did not pre-build an Idea-specific GitHub hook the way 007 did for Task.
