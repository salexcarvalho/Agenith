# Feature Specification: Mobile Project Work

**Feature Branch**: `019-mobile-project-work`

**Created**: 2026-08-14

**Status**: Draft

**Input**: User description: "Add the primary mobile collaboration workflows: ideas, tasks, boards,
comments and approvals. Sources: PRD §22 (Mobile — ideas, tasks, boards/card movement, comments,
approvals, AI assistance, activity/runs summaries are all named in the full mobile scope; full
spatial brainstorm canvas explicitly not a first mobile requirement, mobile receives a simplified
list/card/editor experience per docs/architecture/MOBILE.md's Web-first framing), Constitution IV
(tenant/project isolation), V (API-first — same contracts as Web), XI (security by default). In
scope: list/detail/create/edit Ideas (006), comments, Task list/detail/edit (007), move Tasks
between columns with mobile-friendly interaction, approval inbox and approve/reject (013), Project
activity summaries, AI-assisted writing entry points where supported (a thin trigger into 012's
existing GENERATE-only agent capability — no new AI logic owned by this feature). Out of scope:
full spatial brainstorm editing (009's Web-only canvas), advanced board administration (007's
column/WIP-limit configuration remains Web-only in this feature's scope). Dependencies:
018-mobile-foundation, 006-ideas, 007-boards-tasks, 013-approval-engine (all prepared this session,
provisional pending human review). Pure frontend feature — introduces zero new backend endpoints;
consumes 006/007/013's existing API contracts exactly as Web does (Constitution V), reusing
018's auth/navigation/i18n/theme/API-client foundation."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - User views and manages Ideas on mobile (Priority: P1)

An authenticated Project member browses their Project's Ideas (006) in a list, opens one for detail,
creates a new Idea, edits an existing one's content, and adds/reads comments — all via mobile-
appropriate list/detail/editor screens.

**Why this priority**: Ideas are the entry point of Agenith's planning workflow (per 006's own
priority framing); mobile access to this is foundational to "useful daily project work without
desktop" (backlog acceptance baseline).

**Independent Test**: Can be fully tested by listing a Project's Ideas, opening one, editing its
content, adding a comment, and confirming the changes are reflected identically to what the same
action would produce on Web (same API, same RBAC).

**Acceptance Scenarios**:

1. **Given** an authorized Project member, **When** they view the Ideas list, **Then** they see the
   same Ideas (and lifecycle states, 006) a Web session for the same account would show.
2. **Given** an Idea, **When** the member opens its detail view, **Then** they see its full content,
   lifecycle state, and comment thread.
3. **Given** appropriate permission (006/004's RBAC), **When** the member creates a new Idea or edits
   an existing one, **Then** the mutation is submitted through the same API endpoint Web uses, and
   RBAC is enforced server-side exactly as it is for Web (backlog acceptance baseline "task/idea
   mutations respect RBAC" — this scenario covers the Idea half).
4. **Given** an Idea, **When** the member adds a comment, **Then** it appears in the thread,
   consistent with 006's flat chronological comment model.
5. **Given** a member without edit permission for a specific Idea (e.g., insufficient role), **When**
   they attempt to edit it, **Then** the mobile app reflects the same server-side denial Web would
   show — never allowing an action the API itself would reject.

---

### User Story 2 - User manages Tasks and moves them between Board columns (Priority: P1)

An authenticated Project member browses Tasks (007) in list/detail form, edits Task content, and
moves a Task between Board columns using a mobile-friendly interaction (not requiring
desktop-style drag-and-drop).

**Why this priority**: Equal priority to Story 1 — Task management, especially column movement, is
core daily collaboration work per the backlog's own framing; without it, mobile use is limited to
passive viewing.

**Independent Test**: Can be fully tested by listing a Board's Tasks, opening one, editing its
content, and moving it to a different column via the mobile interaction pattern, confirming the
server-side move (007's atomic check-and-move, WIP-limit enforcement) behaves identically to Web.

**Acceptance Scenarios**:

1. **Given** an authorized Project member, **When** they view a Board's Tasks, **Then** they see
   the same Tasks/columns/positions a Web session would show.
2. **Given** a Task, **When** the member opens its detail view, **Then** they see its full content,
   checklist, comments, and dependency info (007's model).
3. **Given** appropriate permission, **When** the member edits a Task's content, **Then** the
   mutation is submitted through the same API endpoint Web uses.
4. **Given** a Task, **When** the member moves it to a different column via a mobile-appropriate
   interaction (e.g., a "move to" action sheet, not required to replicate desktop drag-and-drop),
   **Then** the same atomic check-and-move/WIP-limit logic (007's FR-008/FR-009) applies
   server-side, with the same 409-on-conflict/WIP-exceeded behavior surfaced clearly on mobile.
5. **Given** a move that would exceed a column's WIP limit, **When** attempted, **Then** the mobile
   app shows a clear rejection, consistent with 007's strict-block (not silent-allow) behavior.

---

### User Story 3 - User reviews and decides pending approvals on mobile (Priority: P1)

An eligible approver views their pending `ApprovalRequest`s (013) in an approval inbox and
approves or rejects each with a rationale, from mobile.

**Why this priority**: Equal priority to Stories 1-2 — the backlog's own acceptance baseline
("approval actions preserve human intent and audit") makes this a safety-relevant capability, not
optional; a human-in-the-loop system whose approvers can't act while away from a desktop
undermines the timeliness of that human oversight.

**Independent Test**: Can be fully tested by viewing a pending approval request on mobile, approving
it with a rationale, and confirming the same server-side effects (013's decision recording, audit
entry, self-approval prohibition) as a Web-submitted decision.

**Acceptance Scenarios**:

1. **Given** an eligible approver, **When** they view their approval inbox, **Then** they see the
   same pending `ApprovalRequest`s 013's existing API would return for their account.
2. **Given** a pending request, **When** the approver approves or rejects it with a rationale,
   **Then** the same 013 API endpoint is called, requiring the same non-empty rationale (013's
   FR-010) and producing the same audit entry.
3. **Given** a request where the approver is also the initiating actor, **When** they attempt to
   decide it, **Then** the mobile app reflects the same self-approval rejection (013's FR-008) Web
   would show — not a separate, potentially inconsistent mobile-side check.
4. **Given** a decided request, **When** viewed later, **Then** its outcome and rationale remain
   visible, consistent with 013's audit trail.

---

### User Story 4 - User views Project activity summaries and requests AI writing assistance (Priority: P2)

An authenticated Project member views a summary of recent Project activity (Idea/Task changes,
approval decisions), and, where supported (e.g., drafting an Idea or Task description), can request
AI-assisted writing help via 012's existing GENERATE-only agent capability, reviewing suggestions
before accepting them.

**Why this priority**: Second priority — activity summaries and AI assistance improve the mobile
experience's usefulness but are not required for the core collaboration loop (Stories 1-3) to be
functional; a member can fully participate in daily work without either.

**Independent Test**: Can be fully tested by viewing a Project's activity summary and confirming it
reflects recent Idea/Task/approval events, then requesting AI writing assistance on an Idea draft
and confirming the suggestion requires explicit acceptance before affecting the Idea's content.

**Acceptance Scenarios**:

1. **Given** an authorized Project member, **When** they view the Project's activity summary,
   **Then** they see recent Idea/Task/approval events, consistent with what Web's equivalent
   activity views (006/007's activity-history endpoints) would show.
2. **Given** an Idea or Task edit screen, **When** the member requests AI writing assistance (where
   the entry point is supported), **Then** a 012 agent run executes at GENERATE risk class,
   producing suggested content.
3. **Given** AI-suggested content, **When** displayed, **Then** it requires the member's explicit
   acceptance before becoming part of the Idea/Task content — never auto-applied (Constitution
   II/III, mirrors 015/016's explicit-acceptance pattern).

---

### Edge Cases

- What happens when a Task move is attempted while offline or the request fails mid-flight? Mirrors
  018's FR-011/FR-012 error-handling foundation — the mobile app shows a clear failure state and
  allows retry; it does not attempt an optimistic local move that could diverge from server state
  (consistent with 018's no-offline-cache scope).
- What happens when an approval request a mobile user is viewing is decided by someone else (a
  different eligible approver) concurrently? The next fetch of the inbox reflects the request as
  already decided — this feature does not need real-time push updates (018's foundation established
  no realtime/WebSocket requirement); a stale view is corrected on next refresh, consistent with the
  "next request denied"-style eventual-consistency precedent used elsewhere this session.
- What happens when a user's RBAC permissions change (e.g., role downgrade) mid-session while a
  mobile list/detail screen is already displaying data fetched under the old permission set? The
  same eventual-consistency behavior applies as above: no data is cached beyond the current screen
  session (data-model.md), so the very next API call (e.g., attempting an edit, or simply
  refreshing the list) re-evaluates permission server-side and reflects the change — a stale
  already-rendered screen is not proactively invalidated, but no action can succeed against the
  server without passing the current, correct RBAC check.
- What happens when a member attempts to access Board administration (column creation, WIP-limit
  configuration) on mobile? Out of scope — this feature's non-goal explicitly excludes "advanced
  board administration"; the mobile app simply does not expose these actions, they remain Web-only.
- What happens when AI writing assistance (Story 4) is requested but the underlying gateway (011)
  fails? Mirrors 015/016's established resilience pattern — the request/edit screen remains fully
  usable for manual authoring; a failed assistance request never blocks manual content entry.
- What happens when a Comment (Idea or Task) is very long or contains rich content beyond plain
  text? This feature does not need to introduce any new comment content model — it renders/submits
  exactly what 006/007's existing comment endpoints already support, whatever that shape is.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The mobile app MUST list a Project's Ideas (006), matching what the same account's Web
  session would show.
- **FR-002**: The mobile app MUST provide an Idea detail view showing full content, lifecycle state,
  and comment thread.
- **FR-003**: The mobile app MUST allow creating and editing Ideas through the same API endpoints
  Web uses, with server-side RBAC enforcement (User Story 1 scenarios 3, 5).
- **FR-004**: The mobile app MUST allow adding comments to an Idea, consistent with 006's flat
  chronological comment model.
- **FR-005**: The mobile app MUST list a Board's Tasks and columns, matching Web's view.
- **FR-006**: The mobile app MUST provide a Task detail view showing full content, checklist,
  comments, and dependency info (007's model).
- **FR-007**: The mobile app MUST allow editing Task content through the same API endpoints Web
  uses.
- **FR-008**: The mobile app MUST allow moving a Task between columns via a mobile-appropriate
  interaction (not required to replicate desktop drag-and-drop), submitting through 007's existing
  atomic check-and-move endpoint, with the same WIP-limit/conflict behavior surfaced clearly (User
  Story 2 scenarios 4-5).
- **FR-009**: The mobile app MUST display an approval inbox listing the authenticated user's
  pending `ApprovalRequest`s (013), matching what 013's existing API would return.
- **FR-010**: The mobile app MUST allow approving/rejecting a pending request with a required
  rationale, through 013's existing decision endpoint — no separate mobile-side approval logic is
  introduced.
- **FR-011**: The mobile app MUST reflect 013's existing self-approval prohibition (FR-008) as a
  server-enforced denial, not a separate client-side check that could diverge from the server's
  actual rule.
- **FR-012**: The mobile app MUST display a Project activity summary reflecting recent Idea/Task/
  approval events, consistent with 006/007's existing activity-history endpoints.
- **FR-013**: Where an Idea/Task editing screen supports it, the mobile app MUST allow requesting AI
  writing assistance via 012's existing GENERATE-only agent capability, presenting suggestions as
  requiring explicit acceptance before affecting content (User Story 4 scenarios 2-3, Constitution
  II/III).
- **FR-014**: A failed/unavailable AI-assistance request MUST NOT block manual content entry on the
  same screen (Edge Cases, mirrors 015/016's resilience pattern).
- **FR-015**: The mobile app MUST NOT expose Board administration actions (column creation, WIP-
  limit configuration) — these remain Web-only in this feature's scope (Edge Cases, explicit
  non-goal).
- **FR-016**: The mobile app MUST NOT expose the full spatial brainstorm canvas (009) — Ideas are
  accessed via list/detail only in this feature, consistent with the explicit non-goal and
  `docs/architecture/MOBILE.md`'s Web-first framing for that capability.
- **FR-017**: Every mutation (Idea/Task create/edit, comment, Task move, approval decision) MUST be
  submitted through the exact same API endpoints and RBAC checks Web uses — this feature introduces
  no new backend endpoints or authorization logic (Constitution V, backlog acceptance baseline
  "task/idea mutations respect RBAC").
- **FR-018**: All interactive elements (lists, detail views, move actions, approval decisions) MUST
  remain usable on small screens — touch-target sizing and layout adapt to mobile form factors
  (backlog acceptance baseline "interactions remain usable on small screens").

### Key Entities

This feature introduces no new backend entities — it is a frontend-only (mobile client) capability
consuming 006/007/012/013's existing API contracts as-is, reusing 018's auth/navigation/i18n/theme
foundation (Constitution V).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of Idea/Task mutations submitted from mobile are authorized server-side using the
  exact same RBAC checks as Web, verified by a representative test suite covering allowed and denied
  paths (FR-003, FR-007, FR-017).
- **SC-002**: 100% of Task moves respect 007's atomic check-and-move and WIP-limit enforcement,
  verified by a representative test suite (FR-008).
- **SC-003**: 100% of approval decisions submitted from mobile produce the same audit entry and
  self-approval enforcement as a Web-submitted decision, verified by a representative test suite
  (FR-010, FR-011).
- **SC-004**: 100% of AI-suggested content requires explicit acceptance before affecting Idea/Task
  content, verified by a representative test suite (FR-013).
- **SC-005**: Zero new backend API endpoints are introduced by this feature, verified by the
  complete absence of any new route added to `apps/api/` as part of this feature's scope (FR-017,
  SC mirrors 018's SC-001 "no mobile-only endpoint" pattern).

## Assumptions

- This feature builds on 018's auth/navigation/i18n/theme/API-client foundation directly — no
  re-implementation of any of that groundwork.
- "AI-assisted writing entry points where supported" (backlog) means this feature adds UI triggers
  into 012's already-built GENERATE-only agent-run capability on specific screens (Idea/Task
  editors) — it does not build any new AI capability, risk class, or approval-gated action; 012
  remains the sole owner of agent-run logic.
- This feature builds on 006/007/013/018's patterns as provisional dependencies (all prepared this
  session pending human review) — if human review of any materially changes the Idea/Task/approval
  data shapes or 018's foundation, this feature requires revalidation.
- Mobile-friendly Task-move interaction (FR-008) is a plan-level UX design choice (e.g., a "move to
  column" action sheet or picker) — the specific interaction pattern is not fixed at the
  requirements level, only that it must not require desktop-style drag-and-drop and must produce the
  same server-side effect as Web's move action.
- Project activity summaries (FR-012) reuse 006/007's existing activity-history read endpoints
  as-is — this feature does not introduce a new aggregated cross-entity activity feed beyond what
  those endpoints already provide.
