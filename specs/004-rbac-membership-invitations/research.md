# Research: RBAC, Membership & Invitations

## Decision 1: Extend 003's tables in place, not a parallel RBAC schema

**Decision**: Alter `OrganizationMembership.role` (enum extension via migration), alter
`ProjectMembership` (add `role`, `approver` columns), add new `WorkspaceMembership` table. No
parallel "v2" membership schema.

**Rationale**: 003's data-model.md explicitly designed `OrganizationMembership.role` as a
single-value enum "so 004 can extend the enum via migration rather than adding a new column," and
`ProjectMembership` as binary membership "explicitly so 004 can add role as an additive column, not
a redesign of this table." Following that design intent avoids a costly migration of existing rows
and keeps 003's endpoints (`POST /organizations`, `POST /projects`, etc.) contract-stable per
Constitution XVII.

**Alternatives considered**: A separate `rbac` module with its own membership tables — rejected,
would create two competing sources of truth for "is this user a member of X" and violate
Constitution XVIII (explicit source-of-truth).

## Decision 2: New `AuthorizationAuditEvent` table, not reuse of 002's `auth_audit_events`

**Decision**: A new table scoped to authorization/RBAC/invitation events, separate from 002's
`auth_audit_events` (authentication events: login/logout/registration/etc.).

**Rationale**: Same reasoning 003's research.md already applied when it declined to reuse
`auth_audit_events` for tenancy CRUD — that table's `event_type` enum is scoped to authentication
specifically. Mixing authorization-lifecycle events into it would conflate two audit domains and
force an ever-growing enum shared across unrelated concerns. A dedicated table keeps each audit
domain's schema honest to what it actually records (Constitution XII, XVIII).

**Alternatives considered**: Extending `auth_audit_events.event_type`'s enum with
`role_assigned`/`invitation_approved`/etc. — rejected for the reason above; also considered a
generic polymorphic audit table across all future features, rejected as premature abstraction (no
current requirement for a unified audit view across domains — YAGNI, and PRD/Constitution do not
mandate one at this stage).

## Decision 3: Invitation expiry checked at action time, not a background job

**Decision**: `ProjectInvitation.expires_at` is a plain timestamp column; expiry is enforced by
comparing `now() > expires_at` at the moment any action (approve/reject/accept) is attempted, not
by a scheduled job that flips state to `expired` proactively.

**Rationale**: Matches 003's research.md precedent of preferring simple server-side checks over
background infrastructure where correctness doesn't require proactive action — nothing in the spec
requires an invitation to visibly transition to "expired" before someone tries to act on it. Avoids
introducing a new scheduled-job mechanism (would be the first in the codebase) for a feature that
doesn't need one. If a "list of pending invitations" view later needs to exclude silently-expired
ones, that's a read-time filter (`expires_at > now()`), not a state-mutation job.

**Alternatives considered**: A Redis-backed TTL/cron sweep to proactively mark expired invitations
— rejected as unnecessary infrastructure for a correctness property fully satisfiable by a
read/action-time check; would also introduce Redis as authoritative for invitation state, violating
Constitution X's "Redis MUST NOT become a hidden relational source of truth."

## Decision 4: Capability matrix as code, not a database-driven policy table

**Decision**: `memberships/domain/capability_matrix.py` — a static, in-code mapping of
`(tenancy_level, role) → set[capability]`, not a database table of role/capability pairs.

**Rationale**: The brief explicitly excludes a "custom role builder UI" from this feature's scope,
meaning the role set and their capabilities are fixed/built-in (PRD §7 names them exhaustively). A
database-driven policy table would imply runtime-configurable capabilities, which is out of scope
and would need its own admin UI/audit/versioning concerns this feature doesn't build. In-code
matrix is directly testable (fail-closed default is a unit test, not an integration test against
seed data) and matches Constitution IX's "built-in product agents/capabilities are versioned with
Agenith" spirit applied to roles.

**Alternatives considered**: DB-backed policy table for future extensibility — rejected as
premature (YAGNI); can be introduced later behind the same interface if a future feature needs
runtime-configurable roles, without changing this feature's call sites.

## Decision 5: WorkspaceMembership auto-creation on invitation acceptance reuses the `workspaces` module, not a new cross-module write

**Decision**: `memberships/application/accept_invitation.py` calls into `workspaces`'s repository
(already established as the extension point for Workspace-scoped data in 003/004's Project
Structure) to create the VIEWER `WorkspaceMembership` row, rather than `memberships` writing
directly to a table it doesn't own the domain concept of.

**Rationale**: Keeps `WorkspaceMembership`'s creation logic co-located with `workspaces`'s existing
Workspace domain rules (matching 003's pattern where `organizations/application/create_organization.py`
calls into `workspaces`'s repository to create the default Workspace transactionally). Avoids
`memberships` accumulating write responsibility for entities it doesn't conceptually own.

**Alternatives considered**: `memberships` owning `WorkspaceMembership` entirely as "its" table
since it's membership-shaped — rejected; `WorkspaceMembership` is scoped data about a Workspace
(like `OrganizationMembership` is scoped data about an Organization, which 003 placed conceptually
under `organizations`'s domain even though `memberships` holds the repository). To keep this
consistent, `WorkspaceMembership`'s repository lives in `workspaces/infrastructure/`, and
`memberships` calls into it — mirroring exactly how 003 structured `OrganizationMembership` under
`organizations` and `ProjectMembership` under `projects`.

## Decision 6: No new backend dependency

**Decision**: Zero new PyPI packages. Role enums, capability matrix, and state machine are all
plain Python + SQLAlchemy enum columns.

**Rationale**: Nothing in this feature's scope needs a workflow/state-machine library, a
policy-engine library (e.g., OPA), or a scheduling library — the invitation lifecycle is 6 states
with straightforward transitions, fully expressible as domain methods with guard clauses.

**Alternatives considered**: A policy-as-code engine (e.g., Open Policy Agent) for the capability
matrix — rejected as significant operational complexity (new sidecar/service) for a fixed, small,
built-in role set; would also conflict with Constitution VI's "microservice extraction requires a
concrete reason + ADR."
