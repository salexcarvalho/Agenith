# Data Model: RBAC, Membership & Invitations

Extends 003's tenancy tables in place (Decision 1, research.md). Table placement mirrors 003:
membership tables live under their parent entity's module (`organizations`, `workspaces`,
`projects`), invitation/audit tables live under `memberships`.

## OrganizationMembership (altered from 003)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | unchanged |
| `organization_id` | UUID, FK → Organization | unchanged |
| `user_id` | UUID, FK → User | unchanged |
| `role` | enum(`OWNER`, `ADMIN`, `MEMBER`) | **altered**: was single-value `OWNER` in 003; migration extends the enum, all existing rows keep `OWNER` (no data change needed — every 003 row is already an OWNER) |
| `created_at` | timestamptz | unchanged |

**Uniqueness**: `(organization_id, user_id)` unique — unchanged from 003.

**Invariant (FR-003)**: An Organization MUST always retain at least one `OWNER` membership row.
Enforced at the application layer (any role-change or removal that would leave zero OWNERs for an
Organization is rejected) — not a DB constraint, since "count of a specific enum value > 0" isn't
expressible as a simple check constraint without a trigger, and application-layer enforcement is
consistent with 003/002's established pattern of business invariants living in `application/`, not
in migrations.

## WorkspaceMembership (new)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `workspace_id` | UUID, FK → Workspace, not null | |
| `user_id` | UUID, FK → User, not null | |
| `role` | enum(`OWNER`, `ADMIN`, `MEMBER`, `VIEWER`), not null | PRD §7 Workspace roles |
| `created_at` | timestamptz, not null | |

**Uniqueness**: `(workspace_id, user_id)` unique.

**Creation rule**: Auto-created with role `VIEWER` when a user accepts a Project invitation and
has no existing row for that Project's Workspace (FR-011, clarify decision). Also directly
assignable by a Workspace/Organization OWNER or ADMIN (User Story 1 scenario 2) independent of the
invitation flow.

## ProjectMembership (altered from 003)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | unchanged |
| `project_id` | UUID, FK → Project | unchanged |
| `user_id` | UUID, FK → User | unchanged |
| `role` | enum(`PROJECT_MANAGER`, `EDITOR`, `MEMBER`, `VIEWER`), not null | **new column**; 003's bootstrap rows (Project creator) backfilled to `PROJECT_MANAGER` in the migration — the creator was implicitly the only member with full control in 003's bootstrap scope, so `PROJECT_MANAGER` is the correct backfill, not `MEMBER` |
| `approver` | boolean, not null, default `false` | **new column**; independent capability flag per PRD §7 ("APPROVER as a capability that may be assigned through policy/role"), not a role value |
| `created_at` | timestamptz | unchanged |

**Uniqueness**: `(project_id, user_id)` unique — unchanged from 003.

**Note on backfill**: 003's `ProjectMembership` creation rule ("creating a Project MUST create a
ProjectMembership row for its creator") means every existing row already represents a Project
creator, so backfilling all to `PROJECT_MANAGER` is correct and requires no ambiguous default.

## ProjectInvitation (new)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `project_id` | UUID, FK → Project, not null | |
| `invitee_user_id` | UUID, FK → User, not null | |
| `inviter_user_id` | UUID, FK → User, not null | who proposed it (FR-005) |
| `suggested_role` | enum(`PROJECT_MANAGER`, `EDITOR`, `MEMBER`, `VIEWER`), not null | proposed at creation; becomes the granted role once approved (spec does not require the approver to change it, so `suggested_role` doubles as the effective role — no separate `approved_role` column needed unless a later feature adds approver-side role editing, which is out of this feature's scope) |
| `state` | enum(`pending`, `approved`, `rejected`, `accepted`, `expired`, `canceled`), not null, default `pending` | state machine, see below |
| `decided_by_user_id` | UUID, FK → User, nullable | set on approve/reject (who decided) |
| `proposed_at` | timestamptz, not null | |
| `decided_at` | timestamptz, nullable | set on approve/reject |
| `accepted_at` | timestamptz, nullable | set on accept |
| `expires_at` | timestamptz, not null | `proposed_at` + fixed window (plan-level constant, e.g. 7 days per research.md) |
| `canceled_by_user_id` | UUID, FK → User, nullable | set on cancel (FR-015: inviter or PM) |

**Uniqueness**: partial unique index on `(project_id, invitee_user_id)` WHERE `state = 'pending'`
— enforces FR-006's "no duplicate pending invitation for the same user/Project pair" at the DB
level, not just application-layer, since this is a concurrency-sensitive invariant (two
simultaneous propose requests should not both succeed).

**State machine** (FR-007–FR-015):

```text
pending --approve--> approved --accept--> accepted   (terminal, access granted)
pending --reject--> rejected                          (terminal, no access)
pending --cancel--> canceled                           (terminal, no access)
approved --cancel--> canceled                           (terminal, no access — a PM or inviter
                                                          can still cancel after approval but
                                                          before acceptance)
pending --expire--> expired    (checked at action time, not proactively)
approved --expire--> expired   (approval does not exempt from expiry, per US5 scenario 4)
```

Any action attempted against a `rejected`/`accepted`/`expired`/`canceled` invitation is rejected —
these are all terminal states.

## AuthorizationAuditEvent (new)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `event_type` | enum(`role_assigned`, `invitation_proposed`, `invitation_approved`, `invitation_rejected`, `invitation_accepted`, `invitation_expired`, `invitation_canceled`, `membership_revoked`) | FR-017 |
| `actor_user_id` | UUID, FK → User, not null | who performed the action |
| `subject_user_id` | UUID, FK → User, nullable | who/what was affected (nullable only for events with no single affected user, though all 8 current event types have one) |
| `organization_id` | UUID, FK → Organization, nullable | tenancy scope of the event, for filtering |
| `workspace_id` | UUID, FK → Workspace, nullable | |
| `project_id` | UUID, FK → Project, nullable | |
| `metadata` | jsonb, nullable | e.g., old/new role for `role_assigned`; kept minimal, no plaintext secrets (Constitution XII) |
| `created_at` | timestamptz, not null | |

**Separate from 002's `auth_audit_events`** per research.md Decision 2.

## Capability matrix (code, not a table — research.md Decision 4)

Represented in `memberships/domain/capability_matrix.py`, not persisted. Illustrative shape (exact
capability names finalized during implementation, not a product decision):

| Level | Role | Capabilities (illustrative) |
|---|---|---|
| Organization | OWNER | assign any Organization/Workspace role, all ADMIN capabilities |
| Organization | ADMIN | assign Workspace roles, create Workspaces |
| Organization | MEMBER | read-only Organization membership |
| Workspace | OWNER/ADMIN | create Projects, assign Workspace roles |
| Workspace | MEMBER | create Projects |
| Workspace | VIEWER | list/read Workspace-visible Projects only, no write |
| Project | PROJECT_MANAGER | approve/reject invitations, assign Project roles, all EDITOR capabilities |
| Project | EDITOR | propose invitations, write Project content (future features) |
| Project | MEMBER | propose invitations (if content-write is a later feature's concern) |
| Project | VIEWER | read-only, no invite capability |

**`approver` flag scope**: FR-008 restricts invitation approve/reject to PROJECT_MANAGER only —
`ProjectMembership.approver` does not widen that in this feature. The column exists (per PRD §7
naming APPROVER as a policy/role-assignable capability) so a future feature can wire it into the
approval check without a schema change; until then it is stored but not read by
`approve_invitation.py`/`reject_invitation.py`, which check `role == PROJECT_MANAGER` exclusively.
This mirrors 003's pattern of adding a column ahead of the feature that activates it (e.g.,
`OrganizationMembership.role`'s enum built for 004 before 004 existed).

**Fail-closed default (Edge Cases)**: any `(level, role, capability)` combination not present in
the matrix returns `False`, never `True`.
