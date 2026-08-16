# Feature Specification: Invitation Discovery & Tenancy Switcher

**Feature Branch**: `027-invitations-tenancy-switcher`

**Created**: 2026-08-16

**Status**: Draft

**Input**: User description: "Feche os 2 últimos gaps confirmados pelo audit specs/024-product-convergence/api-frontend-parity.md que exigem contrato de API novo (não apenas frontend): (1) uma rota descobrível de 'meus convites' pendentes, mais busca de usuário convidável por email em vez de exigir UUID; (2) navegação real de Organização/Workspace além do seletor de projeto, incluindo visibilidade e restauração de projetos arquivados, hoje um beco sem saída (arquivar não tem volta e o projeto some de toda listagem)."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Discover and accept my pending invitations (Priority: P1)

A user who was invited to a Project, and whose invitation has already been approved by a Project Manager, opens a "My invitations" view and sees every pending invitation addressed to them across all Projects — not just the one they happen to have a notification or a direct link for — and accepts (or lets it sit) from that list.

**Why this priority**: Today acceptance requires already knowing the invitation's ID (from a notification or being told out of band); if that notification is missed, dismissed, or the user checks back later, there is no way to find the invitation again. This is the more frequently-hit gap of the two.

**Independent Test**: Invite a user to two different Projects, approve both invitations, and confirm the invitee sees both in a single "My invitations" list and can accept either one directly from it — independent of Story 2.

**Acceptance Scenarios**:

1. **Given** a user has two approved-but-not-yet-accepted invitations to different Projects, **When** they open "My invitations", **Then** they see both, each identified by Project name and suggested role.
2. **Given** a user has no pending invitations, **When** they open "My invitations", **Then** they see a clear empty state, not an error.
3. **Given** a user accepts an invitation from the list, **When** the acceptance succeeds, **Then** it disappears from the list and the user gains the Project membership, matching the existing accept behavior.
4. **Given** an invitation has expired, **When** the user views "My invitations", **Then** the expired invitation is not offered as an actionable item (matching the existing expiry rule enforced on accept).
5. **Given** a pending invitation still awaiting Project Manager approval (not yet approved), **When** the invitee views "My invitations", **Then** it is not shown — there is nothing for the invitee to act on until a Project Manager approves it.

---

### User Story 2 - Invite an existing user by email instead of by ID (Priority: P2)

A Project Manager proposing a new invitation types the invitee's email address instead of having to already know and paste their internal user ID.

**Why this priority**: Lower priority than Story 1 because the current UUID-entry workaround, while poor UX, is at least functional for someone who already has the ID (e.g. copied from the Organization member list); this is a UX quality gap, not a dead end like Story 1's missing discovery.

**Independent Test**: A Project Manager types a registered user's email into the invitation form and the invitation is created against the correct account — independent of Story 1 and Story 3.

**Acceptance Scenarios**:

1. **Given** a Project Manager proposing an invitation, **When** they enter the email of an existing, registered Agenith user, **Then** the invitation is created against that user's account, identical in effect to today's ID-based flow.
2. **Given** a Project Manager enters an email with no matching registered account, **When** they submit, **Then** they see a clear "no account found for this email" message and no invitation is created.
3. **Given** a Project Manager enters an email belonging to a user already a member of the Project, **When** they submit, **Then** the existing "already a member" rejection is surfaced (same as today's ID-based path).

---

### User Story 3 - See and restore an archived Project (Priority: P2)

A Workspace administrator who archived a Project by mistake, or wants to reactivate one that's needed again, finds it in a clearly-marked "archived" section of the Workspace's project list and restores it back to active — instead of the Project silently vanishing from every list with no way back.

**Why this priority**: Archiving is currently a one-way trip with no recovery path anywhere in the product — a real dead end for what should be a routine, reversible administrative action. Equal priority to Story 2 as both are administrative-quality-of-life gaps rather than blocking daily work.

**Independent Test**: Archive a Project, confirm it now appears in a distinct archived view (not the default active list), restore it, and confirm it reappears in the normal project switcher and listings — independently testable of Stories 1-2.

**Acceptance Scenarios**:

1. **Given** an archived Project, **When** an authorized Workspace member views the Workspace's project list, **Then** the archived Project is visible in a distinct "archived" section, clearly labeled, separate from active Projects.
2. **Given** an archived Project, **When** an authorized user restores it, **Then** it becomes active again, reappears in the default project list and the project switcher, and the restoration is auditable.
3. **Given** an active Project, **When** a user without Workspace administration rights looks for archived Projects, **Then** they see none they aren't otherwise authorized to see (no broader visibility than the existing active-project visibility rules).

---

### User Story 4 - Navigate by Organization and Workspace, not only by Project (Priority: P3)

A user who belongs to more than one Organization, or more than one Workspace within an Organization, switches their current Organization/Workspace context directly — to browse that Workspace's Members, Projects, or settings — without first having to already have a Project selected inside it.

**Why this priority**: Lowest priority because the existing persistent project selector (feature 023/024) already lets a user reach any Project they're a member of in one step; this closes the narrower case of wanting to look around a Workspace/Organization (e.g. to create a first Project in it, or check its members) before any Project exists there for them to select.

**Independent Test**: A user who belongs to two Organizations switches their active Organization from the shell, and the Workspace/Members/Settings views scope to the newly-selected Organization — independent of Stories 1-3.

**Acceptance Scenarios**:

1. **Given** a user who belongs to two Organizations, **When** they switch the active Organization from the shell, **Then** Workspace and member management views reflect the newly-selected Organization without requiring a Project first.
2. **Given** an active Organization with multiple Workspaces, **When** the user switches the active Workspace, **Then** the Workspace-scoped views (members, projects) reflect the newly-selected Workspace.
3. **Given** a user with no Organization membership at all (a brand-new account), **When** they open the switcher, **Then** they see a clear empty state directing them to create or join an Organization, not a broken control.

### Edge Cases

- What happens when an invitation is accepted from "My invitations" at the exact moment it expires? → The existing accept-time expiry check remains authoritative; the list is a discovery convenience, not a new source of truth.
- What happens when two different email addresses resolve to the same underlying account (not possible today — email is unique per account) → not applicable; email uniqueness is an existing invariant.
- What happens when a Workspace member restores a Project whose name now collides with an active Project's name in the same Workspace? → Out of scope: Project names are not unique today (no existing uniqueness constraint), so restoration does not need to resolve a collision that archiving itself never prevented.
- What happens when someone without Workspace administration rights attempts to restore a Project directly via the API? → Rejected using the same authorization boundary that already governs `archive` (symmetry: whoever can archive can restore).
- What happens when the Organization/Workspace switcher is opened while the user currently has zero Workspaces in the selected Organization? → Shows an empty state consistent with existing empty-state patterns (e.g. `settingsWorkspacesTitle` empty case already in Settings), not an error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST let a user retrieve every pending, already-approved invitation addressed to them across all Projects in one request, without needing to already know an invitation's identifier.
- **FR-002**: "My invitations" MUST exclude invitations not yet approved by a Project Manager and MUST exclude expired invitations from the actionable list.
- **FR-003**: Accepting an invitation from "My invitations" MUST use the existing accept behavior and authorization rules unchanged.
- **FR-004**: The system MUST let an authorized user resolve a registered account's identity by email when proposing a Project invitation, so the proposer never needs to already know or paste an internal user identifier.
- **FR-005**: Email-based invitee resolution MUST require the same authorization the existing ID-based invitation proposal already requires (the proposer capability on the target Project) — it MUST NOT become a general-purpose, unauthenticated, or unauthorized user directory.
- **FR-006**: The system MUST let an authorized Workspace member view a Project's archived state distinctly from active Projects, scoped by the same visibility rules that already govern active Projects.
- **FR-007**: The system MUST let an authorized user restore an archived Project to active, using the same authorization boundary as archiving, and MUST record the restoration in the audit trail.
- **FR-008**: A restored Project MUST reappear in the default project listings and the project switcher exactly as any other active Project.
- **FR-009**: The system MUST let a user switch their active Organization and, within it, their active Workspace, independent of having any Project selected, and MUST scope Workspace/member management views to that selection.
- **FR-010**: Every new user-facing string added by this feature MUST have both `en-US` and `pt-BR` translations.
- **FR-011**: No requirement in this feature MUST weaken any existing authorization rule — every new read/write surfaces exactly the access the server already grants for the underlying action.

### Key Entities

- **My Invitations view**: A query over existing `ProjectInvitation` records, filtered to `invitee_user_id = caller` and `state = approved` (not a new entity — no new table).
- **Email-based invitee resolution**: A lookup over the existing `User` identity by email, gated by the caller already holding Project invitation-proposal authority — not a new entity.
- **Project archived state**: Already modeled (`Project.archived_at`); this feature adds visibility and a reverse transition (restore), not a new field.
- **Organization/Workspace active selection**: A client-side selection (mirroring the existing project-selector's `localStorage` pattern), not a new server-side entity.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can find and accept an invitation addressed to them without needing any information beyond having logged in — 0% dependency on retaining a notification or being told an invitation ID out of band.
- **SC-002**: A Project Manager can propose an invitation by typing only an email address, with no internal identifier ever required, in under 15 seconds for a registered user.
- **SC-003**: 100% of archived Projects remain discoverable and restorable by an authorized user — 0% permanent, unrecoverable archiving through the standard product flow.
- **SC-004**: A user belonging to multiple Organizations can reach any Workspace they belong to within 2 actions (select Organization, select Workspace) without needing an existing Project in that Workspace.

## Assumptions

- **Invitee must already have an Agenith account**: email-based invitee resolution (Story 2) only resolves to an *existing, registered* account — it does not create a stub account or send a "join Agenith" email to an unregistered address. This matches the current data model (`invitee_user_id` is a required foreign key with no nullable/email-only state) and avoids a schema change; inviting someone with no account remains "ask them to register first," unchanged from today's actual (if undocumented) behavior.
- **Restore reuses archive's authorization boundary exactly**: whichever capability today gates `POST /projects/{id}/archive` also gates the new restore action — this feature does not introduce a new capability or re-litigate who may archive/restore.
- **Organization/Workspace switcher is additive to, not a replacement for, the project selector**: the existing persistent project selector (feature 023/024) is unchanged; this feature adds a coarser-grained selector for when no Project is yet the target.
- **"My invitations" does not include Organization or Workspace-level invitations**: only `ProjectInvitation` exists in the data model today (per feature 004); there is no Organization/Workspace-level invitation entity to discover.
