# Feature Specification: API-Frontend Parity Closeout

**Feature Branch**: `026-api-frontend-parity-closeout`

**Created**: 2026-08-16

**Status**: Draft

**Input**: User description: "Fechar as lacunas remanescentes do audit specs/024-product-convergence/api-frontend-parity.md onde o contrato de API já existe e funciona (testado), mas a interface web nunca foi construída para expor a ação ao usuário: (1) sign out everywhere, (2) gestão de papel de membros de Workspace, (3) editar Idea e transicionar estado, (4) editar/excluir comentário de Idea, (5) editar/excluir comentário de Task, (6) cancelar solicitação de aprovação pelo autor original, (7) excluir registro de memória de projeto e revisar memória entre projetos, (8) relatório de uso de IA por projeto. Cada item já tem endpoint testado no backend; o trabalho é exclusivamente de superfície web. Não envolve nenhuma rota de API nova nem mudança de schema."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Manage Workspace membership and Idea content (Priority: P1)

A Workspace ADMIN/OWNER changes a Workspace member's role from the Workspace member list instead of only viewing it. A Project Manager or Editor edits an Idea's title/description/tags, transitions its state (e.g. Draft → In Review), and edits or deletes their own Idea comments instead of only being able to add new ones.

**Why this priority**: Idea editing/transition is core day-to-day content work (Ideas are a primary work surface, per feature 006), and Workspace role management is the single remaining tenancy-administration gap left after feature 025 closed account lifecycle — both are read-only today despite the server already supporting the mutation.

**Independent Test**: A Workspace ADMIN changes a member's role and sees it reflected immediately; a Project member edits an Idea's fields and transitions its state; both are testable purely against the already-existing API without touching any other story.

**Acceptance Scenarios**:

1. **Given** a Workspace ADMIN/OWNER viewing the Workspace member list, **When** they change a member's role and save, **Then** the member's role updates and the change is reflected in the list without a page reload.
2. **Given** a user with edit capability on an Idea, **When** they edit its title, description, or tags and save, **Then** the Idea reflects the new values and the change appears in its activity history.
3. **Given** a user with transition capability on an Idea, **When** they select a valid next state, **Then** the Idea's state updates and the transition appears in its activity history.
4. **Given** the author of an Idea comment, **When** they edit or delete their own comment, **Then** the comment reflects the edit (with an "edited" indicator) or is removed (with its removal visible in history), and a non-author sees no edit/delete controls on that comment.

---

### User Story 2 - Manage Task comments and cancel approval requests (Priority: P1)

A Task comment author edits or deletes their own comment, matching the same capability Ideas already have. A user who initiated an approval request cancels it before a decision is made, instead of being stuck waiting for an approver to act on a request that is no longer needed.

**Why this priority**: Boards/Tasks are the other primary work surface (feature 007) and the comment-edit asymmetry between Ideas and Tasks is a visible inconsistency; approval cancellation directly affects the Human-in-the-loop workflow (Constitution III) by letting initiators correct their own mistakes without waiting on an approver.

**Independent Test**: A Task comment author edits/deletes their own comment; an approval initiator cancels a pending request and sees it move to a cancelled state — both testable independently of User Story 1.

**Acceptance Scenarios**:

1. **Given** the author of a Task comment, **When** they edit or delete their own comment, **Then** the comment reflects the edit or is removed, and a non-author sees no edit/delete controls on that comment.
2. **Given** a user who initiated a pending Approval Request, **When** they cancel it before any decision is recorded, **Then** the request moves to a cancelled state, is removed from approvers' active inbox, and the cancellation is visible in the request's own history.
3. **Given** an Approval Request that already has a recorded decision, **When** the initiator attempts to cancel it, **Then** the action is rejected (a decision is final) with a clear explanation.

---

### User Story 3 - Review project memory and AI usage (Priority: P2)

A Project Manager reviews what memory records exist for a project, deletes a specific record they no longer want retained, and reviews memory shared into the project from another project via an active grant. A Project Manager or Workspace administrator reviews how much AI usage (requests, cost estimate) a specific project has consumed, distinct from the organization-wide usage dashboard that already exists.

**Why this priority**: These are oversight/audit actions rather than daily work, so they are valuable but lower-frequency than Stories 1-2; Project Memory (feature 014) and AI Gateway usage (feature 011) already track this data server-side, so the gap is purely visibility.

**Independent Test**: A Project Manager deletes one memory record and confirms it disappears from the project's memory list; a Project Manager reviews memory granted from another project via an existing grant; a Project Manager opens the project's AI usage report and sees request/cost figures — each independently testable.

**Acceptance Scenarios**:

1. **Given** a Project Manager viewing a project's memory records, **When** they delete a specific record, **Then** the record no longer appears in the project's memory list.
2. **Given** an active cross-project memory grant into the current project, **When** a Project Manager reviews memory from the granting project, **Then** they see the records made available by that grant, distinct from the current project's own records.
3. **Given** a Project Manager or Workspace administrator viewing a project, **When** they open its AI usage report, **Then** they see the project's own request count and estimated cost, without needing organization-wide admin access.

---

### User Story 4 - Sign out of every device (Priority: P3)

A user who suspects their account is logged in somewhere they no longer control (a shared computer, a lost device) signs out of every active session at once from their account settings, instead of having to revoke sessions individually one at a time.

**Why this priority**: This is a security convenience already fully covered by individual session revocation (feature 002); it is P3 because it is the smallest, lowest-risk gap of the eight and has an existing (if less convenient) workaround.

**Independent Test**: A user with multiple active sessions clicks "sign out everywhere" and confirms all sessions terminate, including the one they used to click the button (they are returned to a logged-out state) — testable independently of every other story.

**Acceptance Scenarios**:

1. **Given** a user with two or more active sessions, **When** they confirm "sign out everywhere" from account settings, **Then** every session for that account is terminated and the current browser is returned to a logged-out state.

---

### Edge Cases

- What happens when a Workspace member's role is changed to remove the last ADMIN/OWNER of a Workspace? → Out of scope for this feature: Workspace role assignment has no last-admin invariant defined anywhere in the product today (only Organization OWNER has one, per feature 025); this feature only exposes the existing `PATCH` contract as-is and does not add a new invariant.
- What happens when a user attempts to edit/delete a comment they did not author? → The control is not shown, and if attempted directly the server's existing 403 (author-only) response is surfaced as a clear error, not treated as success.
- What happens when an Idea transition is attempted to an invalid target state? → The server's existing state-machine validation rejects it; the UI only offers valid next states and surfaces the rejection message if a race occurs (another user transitioned it first).
- What happens when a Project Memory record has no active grant and the viewer is not a Project Manager? → The delete/review actions are not shown; the existing server-side capability check remains the sole authority.
- What happens when a project has zero AI usage yet? → The usage report shows a clear zero-state, not an error.
- What happens when "sign out everywhere" is triggered but the request fails partway (network error)? → The user sees an error and is guided to retry; no partial-success state is presented as complete.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let a Workspace ADMIN/OWNER change another member's Workspace role from the Workspace member list, using the same capability boundary the server already enforces.
- **FR-002**: The system MUST let a user with Idea-edit capability change an Idea's title, description, and tags from the Idea detail view.
- **FR-003**: The system MUST let a user with Idea-transition capability move an Idea to a valid next state from the Idea detail view, offering only states the current state allows.
- **FR-004**: The system MUST let the author of an Idea comment edit or delete that comment, and MUST NOT show edit/delete controls to non-authors.
- **FR-005**: The system MUST let the author of a Task comment edit or delete that comment, and MUST NOT show edit/delete controls to non-authors.
- **FR-006**: The system MUST let the initiator of a pending Approval Request cancel it before a decision is recorded, and MUST clearly reject cancellation of a request that already has a decision.
- **FR-007**: The system MUST let a Project Manager delete a specific Project Memory record from the project's memory view.
- **FR-008**: The system MUST let a Project Manager review memory records made available to the current project through an active cross-project grant, visibly distinguished from the project's own records.
- **FR-009**: The system MUST let an authorized viewer (Project Manager or Workspace administrator) see a project-scoped AI usage report (request count, estimated cost) without requiring organization-wide AI administration access.
- **FR-010**: The system MUST let a user terminate every active session for their account in a single action from account settings, and MUST return the current browser to a logged-out state as part of that action.
- **FR-011**: Every action added by this feature MUST reuse the RBAC/authorization behavior the server already enforces for its underlying endpoint — this feature MUST NOT introduce a new authorization rule, only surface an existing one.
- **FR-012**: Every new user-facing string added by this feature MUST have both `en-US` and `pt-BR` translations, consistent with existing UI.

### Key Entities

- No new entities. This feature surfaces existing Workspace membership, Idea, Idea comment, Task comment, Approval Request, Project Memory record, AI usage record, and Session data through the web client; no new field or table is introduced.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of the eight identified API-frontend gaps have a reachable web control (button, form, or view) exercising the corresponding endpoint, verified by an automated reachability check per gap.
- **SC-002**: A Workspace ADMIN can change a member's role and see the update reflected in under 5 seconds without a manual page reload.
- **SC-003**: 100% of comment edit/delete controls (Idea and Task) are hidden for non-authors in automated tests, with zero instances of a non-author successfully mutating another user's comment.
- **SC-004**: 100% of approval-cancel attempts against a request with a recorded decision are rejected with a clear, non-generic error message.
- **SC-005**: Users can locate and trigger "sign out everywhere" from account settings without needing external documentation (a single click after opening Settings).

## Assumptions

- **No new backend routes**: every gap in scope already has a tested, working API endpoint (confirmed against the current router source before writing this spec); this feature is web-client, component, and i18n work only, per the user's explicit instruction.
- **Existing capability model governs visibility**: which roles see which controls is entirely determined by the capability checks the server already performs (e.g. `Capability.TASK_COMMENT`, `Capability.MEMORY_MANAGE`); this feature does not redefine who can do what, only exposes it.
- **Out of scope**: the two remaining audit items that require **new** backend contracts — a discoverable "my invitations" endpoint with email-based invitee lookup, and any further Organization/Workspace/Project switcher UX beyond what feature 023/024 already shipped — are explicitly out of scope for this feature and remain open follow-up work, since the user's instruction was scoped to gaps where the API already exists.
- **Comment edit indicator**: an edited comment shows a simple "edited" marker (already modeled server-side via `edited_at` on Task comments and mirrored for Idea comments), not a full edit-history view.
- **AI usage report scope**: the project-level usage report reuses the same request/cost figures already computed for the organization-wide dashboard (feature 011), scoped to a single project via the existing `/projects/{project_id}/ai/usage` contract — it does not add new metrics.
