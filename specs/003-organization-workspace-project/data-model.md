# Data Model: Organization, Workspace & Project

Second feature to introduce real domain tables (Constitution X: PostgreSQL system of record,
migration-first). All tables live across the `organizations`/`workspaces`/`projects`/
`memberships` modules' `infrastructure` layers.

## Organization

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `name` | varchar, not null | Not required to be globally unique (Assumptions) |
| `created_by` | UUID, FK → User (identity module), not null | |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

## Workspace

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `organization_id` | UUID, FK → Organization, not null | Immutable after creation (FR-008) |
| `name` | varchar, not null | |
| `is_default` | boolean, not null, default false | True for the auto-created Workspace (FR-002) |
| `archived_at` | timestamptz, nullable | `NULL` = active; set on archive (FR-005) |
| `created_by` | UUID, FK → User, not null | |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

**Archival rule**: archiving MUST be rejected (409, per research.md) while one or more non-archived
Projects reference this Workspace (FR-006).

## Project

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `workspace_id` | UUID, FK → Workspace, not null | Immutable after creation (FR-008) |
| `name` | varchar, not null | |
| `visibility` | enum(`PRIVATE`, `WORKSPACE`), not null | FR-007, FR-012 |
| `archived_at` | timestamptz, nullable | `NULL` = active; set on archive (FR-010) |
| `created_by` | UUID, FK → User, not null | |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

**Visibility semantics** (from Clarifications): `WORKSPACE` = listing-only discoverability — other
Workspace members see this Project's `id`/`name` in listings/search, but reading its content (once
later features add content) or performing any write requires an explicit `ProjectMembership` row.
`PRIVATE` = not listed to non-members at all.

## OrganizationMembership (bootstrap-only)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `organization_id` | UUID, FK → Organization, not null | |
| `user_id` | UUID, FK → User, not null | |
| `role` | enum(`OWNER`), not null | Single role value in this feature's bootstrap scope — full OWNER/ADMIN/MEMBER (PRD §7) is 004's scope; the column exists now so 004 can extend the enum via migration rather than adding a new column |
| `created_at` | timestamptz, not null | |

**Uniqueness**: `(organization_id, user_id)` unique — a user has at most one membership row per
Organization in this feature's scope.

## ProjectMembership (bootstrap-only)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `project_id` | UUID, FK → Project, not null | |
| `user_id` | UUID, FK → User, not null | |
| `created_at` | timestamptz, not null | |

**Uniqueness**: `(project_id, user_id)` unique. No `role` column in this feature — bootstrap
membership is binary (member or not); PRD §7's PROJECT_MANAGER/EDITOR/MEMBER/VIEWER/APPROVER
roles are introduced in 004 as an additive column, not a redesign of this table.

**Creation rule**: creating a Project MUST create a `ProjectMembership` row for its creator in the
same transaction (so the creator retains access under the listing-only WORKSPACE-visibility rule
and under PRIVATE visibility).

## Validation rules (from Functional Requirements)

- `Organization.name`: non-empty, within a reasonable max length (FR-001 acceptance scenario 3).
- `Workspace`/`Project` creation: requester MUST already hold an `OrganizationMembership` (for
  Workspace) or be a member of the parent Workspace's Organization (for Project) — enforced by the
  `memberships`-module authorization dependency (research.md), not by trusting client input.
- `Workspace.archived_at`: settable only when zero non-archived Projects reference the Workspace
  (FR-006).
- `Project.visibility`: one of `PRIVATE`/`WORKSPACE`; no other value permitted (FR-007, FR-009).
- Existence-check responses for any entity the requester lacks a membership relationship to MUST
  be 404, never a distinguishable 403 (FR-016, research.md non-enumeration decision).
