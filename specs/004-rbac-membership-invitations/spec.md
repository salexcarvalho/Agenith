# Feature Specification: RBAC, Membership & Invitations

**Feature Branch**: `004-rbac-membership-invitations`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Implement project/workspace membership, roles, capabilities and the
Project Manager approval flow for invitations. Sources: PRD §7 (RBAC and membership), §8 (Project
privacy — already implemented in 003), Constitution IV (Tenant/project isolation), XI (Security by
default), XII (Auditability). In scope: Workspace and project memberships with full roles (extends
003's bootstrap OrganizationMembership/ProjectMembership), built-in roles and capability checks,
member-generated project invitations, Project Manager approval/rejection, invitation acceptance
that creates minimum workspace association plus project membership, invitation expiry/cancel/
revoke, authorization audit trail. Out of scope: custom role builder UI, cross-organization
invitations, SCIM. Dependency 003-organization-workspace-project (provisional — prepared this
session, awaiting final human review; OrganizationMembership.role and ProjectMembership were
explicitly designed for 004 to extend)."

## Clarifications

### Session 2026-08-13

- Q: Can a Project have more than one PROJECT_MANAGER at the same time, or exactly one? → A:
  Multiple PROJECT_MANAGERs allowed per Project; any one's approve/reject decision is final. This
  keeps the human-in-the-loop approval gate (Constitution III) from becoming a single point of
  failure and matches the Edge Cases fallback behavior already documented.
- Q: What Workspace role should the system automatically grant an invitee who accepts an approved
  Project invitation and has no existing Workspace association? → A: VIEWER — the
  least-privileged Workspace role, sufficient to satisfy PRD §7's "valid Workspace association"
  requirement without granting Workspace-wide capability beyond what the Project invitation
  approved (Constitution IV least-privilege).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Organization owner assigns roles to members (Priority: P1)

An Organization owner (or admin) assigns Organization-level roles (OWNER/ADMIN/MEMBER) to the
people who belong to their Organization, and assigns Workspace-level roles (OWNER/ADMIN/MEMBER/
VIEWER) to control what each person can do within a given Workspace.

**Why this priority**: Every other user story in this feature (invitations, approvals, capability
checks) depends on roles existing and being assignable. Without this, "capability checks" has
nothing to check against.

**Independent Test**: Can be fully tested by an Organization owner changing another member's
Organization role from MEMBER to ADMIN, confirming the change is persisted and immediately affects
what that member is authorized to do.

**Acceptance Scenarios**:

1. **Given** an Organization owner and an existing Organization member, **When** the owner assigns
   that member the ADMIN role, **Then** the member's role is updated and reflected in the next
   authorization check.
2. **Given** a Workspace within an Organization, **When** an Organization owner or admin assigns a
   Workspace role (OWNER/ADMIN/MEMBER/VIEWER) to an Organization member for that Workspace,
   **Then** the assignment is persisted and scoped to that Workspace only (does not alter roles in
   other Workspaces).
3. **Given** a non-owner, non-admin Organization member, **When** they attempt to change another
   member's role, **Then** the system denies the action.
4. **Given** the Organization's sole owner, **When** anyone attempts to remove that owner's OWNER
   role or remove the owner from the Organization, **Then** the system rejects the action (an
   Organization must always retain at least one OWNER; ownership transfer is out of this feature's
   scope per 003's Edge Cases).

---

### User Story 2 - Member proposes a project invitation (Priority: P1)

A Project member with invite capability proposes inviting a person (by their existing Agenith
account) to join a specific Project, optionally suggesting the Project role they should receive.
The invitation does not grant any access by itself.

**Why this priority**: This is the entry point of the invitation lifecycle this feature exists to
build; without it there is nothing for a Project Manager to approve.

**Independent Test**: Can be fully tested by a Project member with invite capability submitting an
invitation for another user, confirming the invitation is created in a pending state and confirming
the invited user has no Project access as a result of this action alone.

**Acceptance Scenarios**:

1. **Given** a Project member whose role includes invite capability, **When** they propose an
   invitation naming an existing Agenith user and a suggested Project role, **Then** a pending
   invitation is created and the invited user has not yet gained any access.
2. **Given** a Project member whose role does not include invite capability (e.g., VIEWER),
   **When** they attempt to propose an invitation, **Then** the system denies the action.
3. **Given** a user who is already a member of the target Project, **When** someone proposes
   inviting them again, **Then** the system rejects the duplicate invitation and explains the user
   is already a member.
4. **Given** a pending invitation already exists for a given user/Project pair, **When** another
   invite is proposed for the same pair, **Then** the system rejects the duplicate rather than
   creating a second pending invitation.

---

### User Story 3 - Project Manager approves or rejects an invitation (Priority: P1)

The Project Manager of a Project reviews pending invitations proposed by other members and either
approves (making the invitation effective and notifying the invitee) or rejects it (closing it
without granting access).

**Why this priority**: This is the human-in-the-loop control point the entire feature exists to
enforce (Constitution III) — access must never become effective without this explicit step, so it
ships alongside User Story 2 as equally critical.

**Independent Test**: Can be fully tested by a Project Manager approving one pending invitation and
rejecting another, confirming the approved invitation becomes acceptable by its invitee while the
rejected one is permanently closed and grants nothing.

**Acceptance Scenarios**:

1. **Given** a pending invitation for their Project, **When** the Project Manager approves it,
   **Then** the invitation becomes effective (acceptable by the invitee) and the invitee is
   notified.
2. **Given** a pending invitation for their Project, **When** the Project Manager rejects it,
   **Then** the invitation is closed permanently, grants no access, and cannot later be approved.
3. **Given** a user who is not the Project Manager of the Project an invitation targets, **When**
   they attempt to approve or reject it, **Then** the system denies the action.
4. **Given** a Project with more than one Project Manager (if the Project's role assignment allows
   it), **When** any one of them approves or rejects a pending invitation, **Then** that single
   decision is sufficient and final for that invitation.

---

### User Story 4 - Invitee accepts an approved invitation (Priority: P2)

A user who has been approved for a Project invitation accepts it, which grants them the minimum
Workspace association required (creating it if they don't already have one) plus the Project
membership with the role determined at approval.

**Why this priority**: Second-order to Stories 2–3 — an invitation must exist and be approved
before acceptance is meaningful, but acceptance is what actually grants access, making it the
functional payoff of the whole flow.

**Independent Test**: Can be fully tested by a user with no prior relationship to a Workspace
accepting an approved invitation to a Project within it, confirming they gain exactly the minimum
Workspace association plus the granted Project role, and can now access that Project.

**Acceptance Scenarios**:

1. **Given** an approved invitation and an invitee who has no existing membership in the target
   Project's Workspace, **When** they accept it, **Then** the system creates the minimum Workspace
   association required by policy plus the Project membership with the approved role, and the
   invitee can now access the Project.
2. **Given** an approved invitation and an invitee who already has a Workspace association (e.g.,
   already a Workspace VIEWER), **When** they accept it, **Then** the existing Workspace
   association is left unchanged (not downgraded or duplicated) and only the Project membership is
   added.
3. **Given** an invitation that has not yet been approved, **When** the invitee attempts to accept
   it, **Then** the system rejects the attempt (acceptance is only possible after approval).
4. **Given** an invitation that has expired (Story 5), **When** the invitee attempts to accept it,
   **Then** the system rejects the attempt and explains the invitation is no longer valid.

---

### User Story 5 - Invitation expiry, cancellation and revoke (Priority: P2)

Pending invitations automatically expire after a bounded period if not acted upon; the original
inviter or the Project Manager can cancel a still-pending invitation before a decision is made; and
a Project Manager can revoke Project membership that was previously granted through an invitation.

**Why this priority**: Closes the lifecycle loop so invitations don't accumulate indefinitely and
mistakes are correctable, but the core grant/approve/accept mechanics (Stories 1–4) deliver the
primary value first.

**Independent Test**: Can be fully tested by letting one invitation age past its expiry window and
confirming it becomes un-actionable, by canceling a second pending invitation and confirming it
closes immediately, and by revoking one already-accepted membership and confirming the affected
user loses Project access on their next request.

**Acceptance Scenarios**:

1. **Given** a pending invitation older than the expiry window, **When** anyone attempts to approve,
   reject, or accept it, **Then** the system treats it as expired and rejects the action.
2. **Given** a still-pending invitation, **When** the original inviter or the Project Manager
   cancels it, **Then** it is closed immediately and cannot later be approved or accepted.
3. **Given** an active Project membership originally granted via an accepted invitation, **When**
   the Project Manager revokes it, **Then** the member loses Project access starting with their
   next server-side request (consistent with 003's Edge Cases revocation guarantee — no proactive
   session termination required).
4. **Given** an invitation that has already been approved but not yet accepted, **When** it ages
   past the expiry window before acceptance, **Then** it also becomes un-acceptable (approval alone
   does not exempt an invitation from expiry).

---

### Edge Cases

- What happens when the Project Manager who would approve an invitation loses their PROJECT_MANAGER
  role or leaves the Project before deciding? The invitation remains pending and can be approved or
  rejected by any other current PROJECT_MANAGER of that Project; if none remain, it stays pending
  until a Project Manager exists again or it expires (no automatic escalation to Workspace/
  Organization owners in this feature's scope).
- What happens when a user is invited to a Project but their Organization membership was revoked
  before they accept? Acceptance MUST be denied — the invitee must still hold a valid path of
  membership (Organization → Workspace) at the moment of acceptance, not just at invitation time.
- What happens if the same user is proposed for two different Projects at once? Each invitation is
  independent per Project; no limit on concurrent pending invitations across different Projects.
- What happens when a capability check is performed for a role/action combination the built-in role
  matrix doesn't explicitly define? The system MUST deny by default (fail closed), never grant an
  unlisted capability.
- What happens when an already-accepted Project membership's role is changed (not revoked, just
  downgraded) directly by the Project Manager outside the invitation flow? This is an ordinary role
  reassignment (User Story 1's mechanics extended to Project scope), not part of the invitation
  lifecycle itself, and takes effect on the member's next server-side request.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST support Organization roles OWNER, ADMIN, MEMBER; Workspace roles
  OWNER, ADMIN, MEMBER, VIEWER; and Project roles PROJECT_MANAGER, EDITOR, MEMBER, VIEWER, with
  APPROVER as an additional capability assignable through role/policy rather than a standalone role
  (PRD §7). In this feature's scope, the APPROVER capability is stored per PRD §7's naming but does
  not widen who may approve/reject invitations beyond PROJECT_MANAGER (FR-008) — it exists so a
  future feature can delegate approval authority without a schema change, but activating that
  delegation is out of this feature's scope.
- **FR-002**: The system MUST allow an Organization OWNER or ADMIN to assign or change another
  member's Organization role, and to assign or change a member's role within a specific Workspace.
  The system MUST also allow a PROJECT_MANAGER to change the Project role (or `approver` flag) of
  an existing Project member directly, without a new invitation cycle — this covers promoting a
  member to PROJECT_MANAGER, changing EDITOR/MEMBER/VIEWER assignments, or granting/revoking the
  `approver` flag on someone already inside the Project. This direct role-assignment path (at all
  three levels) is distinct from the invitation lifecycle (FR-005–FR-013): it changes the role of
  someone already a member, and is not gated by Project Manager approval, because it never grants
  a new person Project access — Project access for a new person only ever arrives through
  invitation (FR-005–FR-013), never through direct assignment.
- **FR-003**: The system MUST guarantee every Organization retains at least one OWNER at all times.
  This guard applies specifically to Organization OWNER; it does not require an equivalent
  single-holder guarantee for Workspace OWNER or Project PROJECT_MANAGER (a Workspace or Project
  may have zero, one, or many holders of those roles). Any action that would remove the last
  Organization OWNER — a role downgrade to ADMIN/MEMBER, or removal of that membership entirely —
  MUST be rejected with a distinguishable error identifying the last-owner constraint, not a
  generic authorization denial.
- **FR-004**: The system MUST define, for every built-in role at every tenancy level, exactly which
  capabilities it grants (including whether it may propose invitations, approve/reject invitations,
  and change other members' roles), and MUST deny any capability not explicitly granted (fail
  closed default per Edge Cases).
- **FR-005**: The system MUST allow a Project member whose role grants invite capability to propose
  an invitation for an existing Agenith user to a specific Project, optionally suggesting a Project
  role for them.
- **FR-006**: The system MUST reject a proposed invitation when the target user is already a
  Project member, or when a pending invitation already exists for the same user/Project pair.
- **FR-007**: A proposed invitation MUST NOT grant any access by itself — it MUST remain in a
  pending state until a PROJECT_MANAGER of the target Project explicitly approves or rejects it.
- **FR-008**: The system MUST allow only a PROJECT_MANAGER of the target Project to approve or
  reject a pending invitation for that Project.
- **FR-009**: Rejecting an invitation MUST close it permanently — it MUST NOT later become
  approvable, acceptable, or otherwise grant access.
- **FR-010**: Approving an invitation is a distinct, separately-persisted step from acceptance —
  approving MUST transition the invitation to `approved` and MUST trigger a notification to the
  invitee, and MUST NOT itself create any Workspace or Project membership row. Project access is
  granted only when the invitee separately performs acceptance (User Story 4, FR-011); an
  implementation MUST NOT collapse approval and acceptance into a single atomic operation, even
  when convenient (e.g., auto-accepting on the invitee's behalf at approval time is prohibited).
- **FR-011**: The system MUST allow an invitee to accept an approved, non-expired invitation,
  which MUST atomically create the minimum Workspace association required by policy (if the
  invitee does not already have one for that Workspace) and the Project membership with the role
  determined at approval; an existing Workspace association MUST be left unchanged, never
  downgraded or duplicated.
- **FR-012**: The system MUST reject acceptance of an invitation that is not approved, is expired,
  or was already accepted/rejected/canceled.
- **FR-013**: The system MUST, at the moment of acceptance, provision the invitee's full
  membership path in a single transaction: an `OrganizationMembership` with role `MEMBER` and a
  `WorkspaceMembership` with role `VIEWER` where the invitee holds none, plus the
  `ProjectMembership` with the approved role. Existing memberships MUST be left untouched, so an
  invitee who already holds a higher role keeps it. Acceptance is the invitee's consent and the
  only moment any of these rows may be created — nobody is enrolled in any scope without
  accepting, and the inviter retains cancel (before acceptance) and revoke (after it).

  *Superseded*: this requirement previously demanded that the invitee already hold an
  Organization membership at acceptance time and refuse otherwise. Since proposing an invitation
  never required the invitee to belong to the Organization — inviting outsiders is the point —
  and no operation in the system creates an `OrganizationMembership` except founding an
  Organization, every real invitation was proposable and approvable but always failed at
  acceptance with `membership_path_invalid`. No Organization could ever gain a second member.
  Found by running `quickstart.md` against a live stack.
- **FR-014**: The system MUST automatically expire a pending invitation, and separately MUST
  automatically expire an approved-but-not-yet-accepted invitation, after the same bounded time
  window measured from proposal — approval MUST NOT reset, extend, or exempt an invitation from
  this expiry. After expiry, in either originating state, the invitation MUST NOT be approvable,
  rejectable, or acceptable.
- **FR-015**: The system MUST allow the original inviter or a PROJECT_MANAGER of the target Project
  to cancel a still-pending invitation before it is approved or rejected, closing it immediately.
- **FR-016**: The system MUST allow a PROJECT_MANAGER to revoke a Project membership previously
  granted through an accepted invitation (or assigned directly); the affected user MUST lose access
  starting with their next server-side request, consistent with 003's revocation guarantee (no
  proactive session termination required in this feature).
- **FR-017**: The system MUST record an auditable trail for every invitation state transition
  (proposed, approved, rejected, accepted, expired, canceled) and every role assignment/change,
  including who performed the action, who/what was affected, and when (Constitution XII).
- **FR-018**: All role-assignment and invitation-lifecycle authorization decisions MUST be enforced
  server-side in the API/domain layer, never trusting client-submitted role or permission claims
  (Constitution IV, XI).
- **FR-019**: The system MUST NOT reveal the existence of a Project, Workspace, or Organization —
  or details about a pending invitation — to a user without a valid access relationship to it,
  consistent with the non-enumeration discipline established in 002/003.

### Key Entities

- **OrganizationMembership** (extended from 003's bootstrap form): Associates a User with an
  Organization; `role` extended from single-value OWNER to the full OWNER/ADMIN/MEMBER enum.
- **WorkspaceMembership** (new): Associates a User with a Workspace and a Workspace role
  (OWNER/ADMIN/MEMBER/VIEWER); did not exist in 003's bootstrap scope.
- **ProjectMembership** (extended from 003's bootstrap form): Associates a User with a Project;
  gains a `role` column (PROJECT_MANAGER/EDITOR/MEMBER/VIEWER) plus an `approver` capability flag,
  replacing 003's binary membership-only model.
- **ProjectInvitation** (new): Represents a proposed invitation of a User to a Project. Has a
  target Project, target User, suggested/approved Project role, inviter, state (`pending`,
  `approved`, `rejected`, `accepted`, `expired`, `canceled`), and relevant timestamps
  (proposed/decided/accepted/expires).
- **AuthorizationAuditEvent** (new, or extends 002's audit pattern if applicable at review time):
  Records role-assignment changes and every invitation state transition with actor, subject,
  action, and timestamp (FR-017).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 100% of invitations that reach an effective (access-granting) state have passed
  through an explicit Project Manager approval step — zero invitations grant access without one,
  verified by a representative negative-path test suite.
- **SC-002**: 100% of role-assignment and invitation-authorization decisions are enforced
  server-side; no capability check exists only in client-side code, verified the same way 003's
  SC-002 was verified.
- **SC-003**: An invitee who accepts an approved invitation gains working Project access
  (verifiable via an authorized request) within the same request/response cycle as the acceptance
  action — no separate manual step required.
- **SC-004**: A revoked Project membership stops granting access on the member's very next
  server-side request, 100% of observed cases.
- **SC-005**: Every invitation state transition and role-assignment change is traceable after the
  fact to who performed it, who/what was affected, and when, for 100% of transitions.

## Assumptions

- "Existing Agenith user" for invitation targets means the invitee must already have a registered
  and verified account (002); inviting someone by email who has no account at all is out of scope
  for this feature (no invite-then-register flow here).
- A Project may have more than one PROJECT_MANAGER (the built-in role can be assigned to multiple
  members); any one of them approving/rejecting is sufficient — no multi-approver consensus
  requirement in this feature.
- The invitation expiry window's exact duration is a plan-level detail (a reasonable default, e.g.
  7 days) rather than a product decision requiring human input — it does not change the shape of
  the feature's requirements, only a tunable value.
- Notification delivery on approval reuses 002's `NotificationPort`/email adapter; no new
  notification channel is introduced by this feature.
- WorkspaceMembership is genuinely new (003 only had OrganizationMembership and
  ProjectMembership); the "minimum Workspace association required by policy" in FR-011 means
  creating a WorkspaceMembership row (role VIEWER by default, the least-privileged Workspace role)
  when the invitee doesn't already have one for that Workspace — sufficient to satisfy PRD §7's "a
  ProjectMember implies a valid Workspace association" without granting any Workspace-level
  capability beyond what VIEWER provides.
- Ownership transfer (moving the OWNER role to a different user, or an Organization surviving its
  sole owner leaving) remains out of scope, carried over from 003's Edge Cases — FR-003 only
  guards against an Organization being left with zero owners, it does not implement a transfer flow.
