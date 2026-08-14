# Feature Specification: Organization, Workspace & Project

**Feature Branch**: `003-organization-workspace-project`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Create the tenancy hierarchy Organization → Workspace → Project and the
project-centric navigation model. Sources: PRD §5 (Tenancy and navigation), §7 (RBAC and
membership — bootstrap ownership only, full RBAC is 004), Constitution IV (Tenant/project
isolation) and V (API-first architecture), specs/backlog/003-organization-workspace-project.md.
In scope: Organization creation/bootstrap, Workspace CRUD within organization, Project CRUD within
workspace, Project visibility PRIVATE/WORKSPACE, user project switcher and multi-project home,
tenant-aware query boundaries enforced server-side. Out of scope: RBAC capabilities beyond
ownership bootstrap (004), public projects, billing. Dependency 002-identity-authentication is
complete — a User identity with session-based auth already exists."

## Clarifications

### Session 2026-08-13

- Q: When a Project has visibility WORKSPACE, exactly what can another member of that same
  Workspace see about it before full RBAC (004) exists — just that it exists in a list, or also
  its content? → A: Listing-only. WORKSPACE-visible Projects appear in workspace-level
  listings/search for other workspace members, but opening/reading the Project's actual content
  still requires explicit Project membership (bootstrap `ProjectMembership`).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bootstrap an organization and first workspace (Priority: P1)

A newly registered and verified user creates their first Organization, which automatically
establishes them as its owner and provisions a default Workspace so they have somewhere to create
a Project right away.

**Why this priority**: Nothing else in this feature (or in any later tenancy-dependent feature) has
meaning without an Organization and at least one Workspace existing. This is the entry point to
the entire tenancy hierarchy.

**Independent Test**: Can be fully tested by a verified user submitting an organization name,
confirming an Organization is created with that user as owner, and confirming exactly one
Workspace exists under it afterward.

**Acceptance Scenarios**:

1. **Given** a verified user with no existing Organization membership, **When** they create an
   Organization by submitting a name, **Then** the Organization is created, the user becomes its
   owner, and a default Workspace is created within it.
2. **Given** a user who already owns or belongs to at least one Organization, **When** they create
   another Organization, **Then** a second, independent Organization is created without altering
   membership or data in the first one.
3. **Given** an Organization name that is empty or exceeds the maximum allowed length, **When** a
   user submits it, **Then** the system rejects the request and explains which rule was violated.

---

### User Story 2 - Manage workspaces within an organization (Priority: P2)

An organization owner creates, renames, and archives Workspaces within their Organization to
represent different areas of work (e.g., different departments, product lines, or client
engagements).

**Why this priority**: Second in priority because it depends on User Story 1's Organization
existing, but is required before any meaningful multi-project structure can exist beyond the
default workspace.

**Independent Test**: Can be fully tested by creating a Workspace under an existing Organization,
renaming it, and archiving it, confirming each action is reflected and that archived workspaces
are excluded from default active-workspace listings.

**Acceptance Scenarios**:

1. **Given** an Organization the user owns, **When** they create a new Workspace with a valid
   name, **Then** the Workspace is created within that Organization and appears in the
   Organization's workspace list.
2. **Given** an existing Workspace, **When** the owner renames it, **Then** the new name is
   persisted and reflected everywhere the workspace is referenced.
3. **Given** an existing Workspace with no projects, **When** the owner archives it, **Then** it
   is excluded from default active-workspace views but not permanently deleted.
4. **Given** a Workspace that still contains one or more non-archived Projects, **When** the owner
   attempts to archive it, **Then** the system rejects the request and reports how many active
   Projects are blocking the archive, without archiving anything.

---

### User Story 3 - Manage projects within a workspace (Priority: P1)

A workspace member with sufficient standing creates a Project within a Workspace, sets its
visibility (PRIVATE or WORKSPACE), and can rename or archive it later.

**Why this priority**: Equal priority to User Story 1 — Projects are the unit every other Agenith
feature (ideas, boards, tasks, files, AI) attaches to. Without Project creation, no downstream
feature has anywhere to store its data.

**Independent Test**: Can be fully tested by creating a Project within a Workspace with an explicit
visibility setting, confirming it is retrievable by an authorized member and not retrievable by an
unauthorized one.

**Acceptance Scenarios**:

1. **Given** a Workspace the user belongs to, **When** they create a Project with a name and a
   visibility of PRIVATE, **Then** the Project is created, belongs to exactly that Workspace and
   its parent Organization, and is visible only to its explicit members.
2. **Given** a Workspace the user belongs to, **When** they create a Project with visibility
   WORKSPACE, **Then** the Project appears in that Workspace's listings/search for other Workspace
   members (listing-only discoverability), while reading its content or performing write actions
   still requires explicit Project membership.
3. **Given** an existing Project, **When** an authorized user renames or changes its visibility,
   **Then** the change is persisted and immediately reflected in listings and access checks.
4. **Given** an existing Project, **When** an authorized user archives it, **Then** it is excluded
   from default active-project views but its data is retained, not deleted.

---

### User Story 4 - Navigate and switch between multiple projects (Priority: P2)

A user who belongs to more than one Project across one or more Workspaces/Organizations uses a
project switcher to move between them, and sees a home view that aggregates their accessible
projects and assigned work without ever revealing projects they do not have access to.

**Why this priority**: Depends on User Stories 1–3 existing (there must be multiple projects to
switch between), but is the direct product-facing payoff of building the tenancy hierarchy at all
— per PRD §5, "the home experience must aggregate projects and assigned work without leaking
unauthorized project context."

**Independent Test**: Can be fully tested by a user who belongs to two or more Projects across
different Workspaces, confirming the switcher lists exactly the Projects they belong to (and none
they don't), and that selecting one loads that Project's context.

**Acceptance Scenarios**:

1. **Given** a user who belongs to multiple Projects across multiple Workspaces, **When** they
   open the project switcher, **Then** they see exactly the Projects they have access to, grouped
   by Workspace/Organization, and no others.
2. **Given** a user who belongs to zero Projects, **When** they view their home experience,
   **Then** the system presents a clear empty state guiding them to create or join a Project
   rather than an error or blank screen.
3. **Given** a user viewing their home aggregation, **When** the view loads, **Then** it reflects
   only Projects and work items the user is authorized to see, verified server-side, not filtered
   only in the client.

---

### Edge Cases

- What happens when a user's Organization/Workspace/Project membership is revoked while they have
  that Project open in an active session? The next server-side request under that context MUST be
  denied; the system does not need to proactively push a session-termination signal in this
  feature (real-time revocation propagation is not required here).
- What happens when two Workspaces within the same Organization have identical names? Names are
  not required to be globally unique across Workspaces or Projects — only Organization ownership
  and membership determine access, so duplicate display names are allowed but each entity has a
  distinct stable identifier.
- What happens when a user attempts to access a Project by guessing or reusing an old identifier
  after their membership was removed? The system MUST deny access server-side, returning a
  not-found or forbidden response that does not confirm or deny the Project's existence to an
  unauthorized caller.
- What happens when the last owner of an Organization tries to leave or be removed? Out of scope
  for this feature's bootstrap-only ownership model — full ownership-transfer and multi-owner
  handling is part of 004's RBAC/membership work; this feature only guarantees the creating user
  is the initial owner.
- What happens when a Workspace is archived while a Project inside it is still active? Per User
  Story 2's acceptance scenario 4, archiving a Workspace with active Projects requires explicit
  handling (block or confirm) — not a silent cascade archive.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST allow a verified, authenticated user to create an Organization by
  providing a name, becoming that Organization's owner upon creation.
- **FR-002**: The system MUST automatically create exactly one default Workspace within a newly
  created Organization.
- **FR-003**: The system MUST allow an Organization owner to create additional Workspaces within
  that Organization, each with a name.
- **FR-004**: The system MUST allow an Organization owner to rename an existing Workspace.
- **FR-005**: The system MUST allow an Organization owner to archive a Workspace, removing it from
  default active-workspace views without deleting its data.
- **FR-006**: The system MUST block archiving a Workspace that still contains one or more
  non-archived Projects, rejecting the request and reporting how many active Projects are
  blocking it, so the user can archive or reassign them first. This applies identically to the
  auto-created default Workspace (FR-002) — there is no special case exempting it. Workspace
  archival is never a silent cascade over active Projects.
- **FR-007**: The system MUST allow an authorized Workspace member to create a Project within that
  Workspace, specifying a name and a visibility of either PRIVATE or WORKSPACE.
- **FR-008**: Every Project MUST belong to exactly one Workspace, and every Workspace MUST belong
  to exactly one Organization — this relationship MUST be immutable after creation in this
  feature's scope (moving a Project between Workspaces is not supported here).
- **FR-009**: The system MUST allow an authorized user to rename a Project or change its
  visibility between PRIVATE and WORKSPACE.
- **FR-010**: The system MUST allow an authorized user to archive a Project, removing it from
  default active-project views without deleting its data.
- **FR-011**: The system MUST enforce, server-side, tenant boundaries at each of the three levels
  independently — never inferred by traversal from one level to another: (a) a user may read/act
  on an Organization only with an `OrganizationMembership` for that specific Organization; (b) a
  user may create or manage a Workspace only with an `OrganizationMembership` for that Workspace's
  parent Organization; (c) a user may read a PRIVATE Project's content, or write to any Project,
  only with a `ProjectMembership` for that specific Project — Organization or Workspace membership
  alone is never sufficient for Project content access. This applies regardless of what the client
  requests or displays.
- **FR-012**: A PRIVATE Project MUST be visible only to its explicit members. A WORKSPACE Project
  MUST appear in listings/search for other members of its parent Workspace (listing-only
  discoverability: name and existence, not content), but reading its content and all write actions
  still require explicit Project membership (full membership/role mechanics beyond this bootstrap
  are 004's scope).
- **FR-013**: The system MUST provide a project switcher that lists exactly the Projects the
  requesting user is authorized to access, grouped by Workspace and Organization.
- **FR-014**: The system MUST provide a home view that aggregates the user's accessible Projects
  and assigned work items without relying solely on client-side filtering to enforce which items
  are shown.
- **FR-015**: The system MUST present a clear empty state (not an error or blank view) when a user
  belongs to zero Projects.
- **FR-016**: The system MUST NOT reveal the existence of an Organization, Workspace, or Project to
  a user without a valid access relationship to it. This applies uniformly to all three entity
  levels and to both read and write requests: an unauthorized request MUST receive the same
  not-found-shaped response whether the entity exists and the user lacks access, or the entity
  does not exist at all — never a distinguishable "forbidden" response that would confirm
  existence, consistent with the non-enumeration discipline already established in 002 (SC-006).
- **FR-017**: The system MUST record who created each Organization, Workspace, and Project, along
  with creation and last-modified timestamps.

### Key Entities

- **Organization**: The top-level tenancy boundary. Has a name, an owner (the creating User),
  creation/update timestamps. Owns one or more Workspaces.
- **Workspace**: Belongs to exactly one Organization. Has a name, an active/archived state,
  creation/update timestamps. Owns one or more Projects. A default Workspace is auto-created with
  every new Organization.
- **Project**: Belongs to exactly one Workspace (and transitively, one Organization). Has a name, a
  visibility (`PRIVATE` or `WORKSPACE`), an active/archived state, creation/update timestamps. This
  is the entity every later feature (ideas, boards, tasks, files, AI) attaches its data to.
- **OrganizationMembership** (bootstrap-only in this feature): Associates a User with an
  Organization as its owner at creation time. Full multi-member roles (OWNER/ADMIN/MEMBER per PRD
  §7) are introduced in 004; this feature only guarantees the creator becomes owner.
- **ProjectMembership** (bootstrap-only in this feature): Associates a User with a Project they
  have access to, minimally sufficient to support the project switcher and home aggregation (FR-013,
  FR-014). Full role-based permissions (PROJECT_MANAGER/EDITOR/MEMBER/VIEWER/APPROVER per PRD §7)
  are introduced in 004.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A newly verified user can go from having no Organization to having a created
  Organization, default Workspace, and first Project ready to use in under 3 minutes of active
  effort.
- **SC-002**: 100% of read/write requests against an Organization, Workspace, or Project are
  authorized server-side; no tenant-boundary check exists only in client-side code, verified by a
  representative negative-path test suite covering all three entity levels.
- **SC-003**: A user with access to N Projects across multiple Workspaces sees exactly N Projects
  in the project switcher and home aggregation — zero false positives (unauthorized projects
  shown) and zero false negatives (authorized projects missing) across a representative test run.
- **SC-004**: A user with zero Projects is shown a guided empty state, not an error, in 100% of
  observed cases.
- **SC-005**: Archiving a Workspace that still contains active Projects never silently removes or
  hides those Projects' data without the explicit confirmation/block behavior required by FR-006.

## Assumptions

- "Verified user" reuses the User/session model from 002-identity-authentication; this feature
  adds no new authentication mechanism.
- Organization/Workspace/Project archival is a soft-delete/hide semantic (data retained, excluded
  from default views) — hard deletion is out of scope for this feature and is not addressed here.
- The bootstrap `OrganizationMembership`/`ProjectMembership` concepts in this feature are the
  minimum needed to prove tenant isolation and support navigation; they are explicitly expected to
  be extended (not replaced) by 004's full RBAC role model, per the backlog's declared dependency
  ordering.
- Moving a Project between Workspaces, or a Workspace between Organizations, is not supported in
  this feature — the hierarchy is immutable after creation here (FR-008). A future feature may
  introduce this if a real product need arises.
- Workspace/Project name uniqueness is not enforced globally or even within a parent — display
  names may collide; only stable identifiers are used for access control and references.
- Un-archiving (restoring) an archived Workspace or Project is out of scope for this feature — no
  requirement addresses it; archival is a one-way state transition here, and un-archive can be
  added later without breaking this feature's data model.
- The auto-created default Workspace (FR-002) follows the exact same archival rules as any other
  Workspace (FR-006) — it is not a special case that bypasses the active-Projects block.
