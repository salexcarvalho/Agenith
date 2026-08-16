# Implementation Plan: Invitation Discovery & Tenancy Switcher

**Branch**: `027-invitations-tenancy-switcher` | **Date**: 2026-08-16 | **Spec**: [spec.md](./spec.md)

## Summary

Two small backend contract additions (memberships module: "my invitations" + email-based
invitee lookup; projects module: archived-project visibility + restore, both additive/no schema
change) plus one real UX dead-end fix (the Members page cannot reach Organization/Workspace
member management at all when the caller has zero Projects, because it derives org/workspace
solely from the currently-selected Project). No migration required — `Project.archived_at`
already exists; restore is the existing `update()` repository method with `archived_at=None`.

## Technical Context

**Language/Version**: Python 3.11 (FastAPI backend), TypeScript/React (web) — unchanged stack

**Primary Dependencies**: None new

**Storage**: PostgreSQL — no migration; reuses existing `project_invitations`/`projects` columns

**Testing**: pytest (backend), Vitest (web)

**Target Platform**: Web (mobile unaffected/out of scope, matching 025/026 precedent)

**Project Type**: Web app within existing modular monolith

**Constraints**: FR-011 — no new/weakened authorization; every new route reuses the exact
capability/role check the equivalent existing route already enforces

**Scale/Scope**: 2 new backend routes (`GET /invitations/mine`,
`GET /projects/{id}/invitations/lookup`), 1 modified + 1 new route (`GET
/workspaces/{id}/projects?include_archived=`, `POST /projects/{id}/unarchive`), 2 new audit
event types, ~6 frontend files touched

## Constitution Check

- **I. Spec-Driven Development** — PASS. spec.md (027) precedes implementation.
- **IV. Tenant/project isolation** — PASS. "My invitations" filters strictly by
  `invitee_user_id = caller`; email lookup requires the caller's existing Project
  invitation-proposal authority (FR-005); archived visibility/restore reuse the existing
  Project-scoped membership check.
- **XI. Security by default** — PASS. No new unauthenticated or under-authorized surface —
  email lookup is scoped to a specific Project the caller already administers, not a directory.
- **XII. Auditability** — Real finding, fixed here: `POST /projects/{id}/archive` currently
  writes **no** audit event at all. Since this feature adds `restore` and FR-007 requires
  restoration to be auditable, both `archive` and `restore` gain a proper
  `AuthorizationAuditEventType` entry for consistency (an unaudited restore next to an audited
  archive would be a worse asymmetry than today's status quo).
- **XIII/XIV. i18n, accessible UI** — PASS. New strings get both locales; reuses existing
  `ds-table`/`ds-dialog`/`Button` components.
- **XVI. Quality gates** — PASS. RBAC negative-path tests planned for both new routes (wrong
  project, no capability, expired invitation excluded, etc).
- **XVII. Backward compatibility** — PASS. `include_archived` is an additive opt-in query param
  (defaults preserve current behavior); `ProjectResponse.archived_at` is an additive field.

No violations.

## Project Structure

```text
specs/027-invitations-tenancy-switcher/
├── plan.md / research.md / data-model.md / quickstart.md / contracts/ / tasks.md

apps/api/src/agenith/
├── memberships/
│   ├── application/
│   │   ├── list_my_invitations.py        # new
│   │   └── lookup_invitee_by_email.py     # new
│   ├── domain/entities.py                 # + PROJECT_ARCHIVED, PROJECT_RESTORED audit types
│   ├── infrastructure/repository.py       # + list_pending_invitations_for_invitee
│   └── api/router.py                      # + GET /invitations/mine, GET /projects/{id}/invitations/lookup
└── projects/
    ├── application/
    │   ├── archive_project.py             # + audit event
    │   └── restore_project.py             # new
    ├── infrastructure/repository.py       # list_for_member/list_visible_in_workspace gain include_archived param (already exists internally, just exposed)
    └── api/router.py                      # + POST /{id}/unarchive, include_archived query param, ProjectResponse.archived_at

apps/web/src/features/
├── members/
│   ├── MyInvitations.tsx                  # new — rendered in Settings > Account
│   ├── AccessGovernance.tsx               # invite-by-email instead of ID
│   ├── MembersList.tsx                    # Organization/Workspace switcher fallback when no current Project
│   └── api/membersClient.ts               # + fetchMyInvitations, lookupInviteeByEmail
├── settings/
│   ├── AccountSettings.tsx                # + <MyInvitations />
│   ├── TenancyManagement.tsx              # + archived projects section, restore action
│   └── api/settingsClient.ts              # + include_archived param, restoreProject
```

**Structure Decision**: Extends the existing `memberships` and `projects` modules (owners of
this data) and existing frontend feature folders — no new module boundary.

## Complexity Tracking

*No Constitution violations — table omitted.*
