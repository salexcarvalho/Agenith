# Tasks: Workspace Navigation & Visual Structural Review

**Input**: Design documents from `/specs/023-frontend-workspace-review/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md (all present)

**Tests**: Included — this project's established Definition of Done (Constitution XVI) requires
RBAC-negative-path integration tests for every new endpoint and component tests for every new
screen, matching the pattern already used across specs 001-022.

**Organization**: Tasks are grouped by user story (US1 = P1, US2 = P2, US3 = P3), each
independently testable per `quickstart.md`.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [x] T001 Write `specs/023-frontend-workspace-review/audit.md`: for each of the 11 `NAV_ITEMS`
      in `apps/web/src/shell/routes.tsx`, record actual backend state and actual frontend state.

---

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: Complete before any user story phase.

- [x] T002 Re-verify Overview, Brainstorm, Ideas, Runs, and Members each still open a working,
      data-backed screen (not a regression to a bare heading) — manual pass against the running
      dev stack, recorded in `audit.md` from T001.

**Checkpoint**: Gap map confirmed accurate — user story implementation can begin.

---

## Phase 3: User Story 1 - See and reach every module the product promises (Priority: P1) 🎯 MVP

**Goal**: Boards, Tasks, Files, and Integrations become real, reachable screens; AI is retired as
a separate nav item. Zero new backend — every screen is built against contracts that already
exist and are already tested (specs 007/008/016). Tasks is a client-side aggregation across a
project's boards (see `audit.md`'s note) — no new endpoint.

**Independent Test**: Sign in, open a project with existing data, click every navigation item —
each opens a working screen with real data or a real empty state (`quickstart.md` §1-2).

### Tests for User Story 1

- [x] T003 [P] [US1] Component test: Boards list renders project boards and an empty state when
      none exist, in `apps/web/tests/boards/BoardsList.test.tsx`
- [x] T004 [P] [US1] Component test: Board detail renders columns and tasks, and moving a task
      calls `POST /tasks/{id}/move`, in `apps/web/tests/boards/BoardDetail.test.tsx`
- [x] T005 [P] [US1] Component test: Tasks screen aggregates tasks across all of a project's
      boards into one list, in `apps/web/tests/tasks/TasksList.test.tsx`
- [x] T006 [P] [US1] Component test: Files screen uploads (via presigned URL), lists, downloads,
      and deletes a file, in `apps/web/tests/files/FilesList.test.tsx`
- [x] T007 [P] [US1] Component test: Integrations screen renders `RepositoryLinkSelector` for a
      project, in `apps/web/tests/integrations/IntegrationsPage.test.tsx`. Scope note (found
      during implementation; resolved by feature 024): `ConnectionPanel` needed an org id, which no public endpoint let
      the web client resolve from a project today, and it's an org-admin action
      (`INTEGRATIONS_GITHUB_CONNECT`, OWNER-only) — out of place on a project-level nav screen
      regardless. `IssueDraftReview`/`IssueStatusBadge` are task-scoped, not project-scoped —
      they belong on a Task detail view, which this feature's Boards screen doesn't build a full
      version of. Both tracked in `gap-inventory.md` (T052), not silently dropped.
- [x] T008 [P] [US1] Test: `NAV_ITEMS` has no `AI` entry and `Boards`/`Tasks`/`Files`/
      `Integrations` are `available: true`, in `apps/web/tests/shell/nav-items.test.tsx`
      (extends the existing "11 PRD §5 entries" test — count becomes 10 once `AI` is removed;
      update the literal `toHaveLength` assertion, don't just add around it)

### Implementation for User Story 1

- [x] T009 [P] [US1] Create `apps/web/src/features/boards/api/boardsClient.ts` —
      `fetchProjectBoards(projectId)` (`GET /projects/{id}/boards`), `fetchBoard(boardId)`
      (`GET /boards/{id}`), `fetchBoardTasks(boardId)` (`GET /boards/{id}/tasks`),
      `moveTask(taskId, ...)` (`POST /tasks/{id}/move`). Confirm the exact response envelope from
      `apps/api/src/agenith/boards/api/router.py` and `apps/api/src/agenith/tasks/api/router.py`
      before writing types — do not guess the shape (this session already found and fixed one
      client/server contract mismatch; verify, don't repeat it).
- [x] T010 [US1] Create `apps/web/src/features/boards/BoardsList.tsx` — lists a project's boards
      via `useTenancyContext`, links to board detail, empty state per FR-013/design-system.md
      conventions (depends on T009)
- [x] T011 [US1] Create `apps/web/src/features/boards/BoardDetail.tsx` — renders columns and
      tasks, task move action calls `POST /tasks/{id}/move` (depends on T009)
- [x] T012 [P] [US1] Create `apps/web/src/features/tasks/api/tasksClient.ts` —
      `fetchProjectTasks(projectId)`: calls `boardsClient.fetchProjectBoards` then
      `fetchBoardTasks` per board, flattens into one list annotated with board id/name and column
      (depends on T009)
- [x] T013 [US1] Create `apps/web/src/features/tasks/TasksList.tsx` — flat, project-wide task
      list with board/column labels, links each task back into its board's detail view, empty
      state (depends on T012)
- [x] T014 [P] [US1] Create `apps/web/src/features/files/api/filesClient.ts` — upload-URL request
      + confirm (`POST /projects/{id}/files/upload-url`, `POST /files/{id}/confirm-upload`),
      list (`GET /projects/{id}/files`), download (`GET /files/{id}/download-url`), delete
      (`DELETE /files/{id}`). Confirm exact envelope from
      `apps/api/src/agenith/files/api/router.py` before writing types.
- [x] T015 [US1] Create `apps/web/src/features/files/FilesList.tsx` — upload control, list,
      download link, delete action, empty state (depends on T014)
- [x] T016 [US1] Create `apps/web/src/features/integrations/IntegrationsPage.tsx` composing
      `RepositoryLinkSelector` for the current project (see T007 scope note) — no new API client
      needed, reuses `githubClient.ts`
- [x] T017 [US1] Update `apps/web/src/shell/routes.tsx`: remove the `AI` entry entirely; set
      `Boards`, `Tasks`, `Files`, `Integrations` to `available: true`; update the file's own
      comment (currently claims "Overview/Members available now via 003/004" — the exact claim
      T001's audit exists to correct) to describe the real state per FR-002
- [x] T018 [US1] Update `apps/web/src/shell/FeaturePage.tsx` and `apps/web/src/main.tsx`: add
      cases for `/boards` → `BoardsList`, `/boards/:boardId` → `BoardDetail` (own top-level
      `<Route>` in `main.tsx`, matching the existing `/ideas/:ideaId` pattern — `FeaturePage`
      only matches exact `NAV_ITEMS` paths), `/tasks` → `TasksList`, `/files` → `FilesList`,
      `/integrations` → `IntegrationsPage` (depends on T010, T011, T013, T015, T016)
- [x] T019 [P] [US1] Add `en-US` and `pt-BR` i18n keys for all new Boards/Tasks/Files/Integrations
      screen strings (list titles, empty states, upload/download/delete labels) in
      `apps/web/src/i18n/messages.ts`, per Constitution XIII
- [x] T020 [US1] Apply the unified token system to every screen added in this phase: fixed a
      real cross-cutting bug found while doing this — `.shell-feature-page h1` styling never
      applied to any screen using its own class (Members included), because every new screen
      renders `<section className="own-class">`, not `shell-feature-page`. Rescoped the heading
      rule to `.app-shell-content > section > h1` (applies to every screen uniformly) and added a
      shared row-list pattern (`shell.css`) reused by Members/Boards/Tasks/Files instead of each
      screen inventing its own list styling — formalized in `design-system.md` (Phase 5).

**Checkpoint**: User Story 1 fully functional — every promised module is reachable and works
end-to-end against existing backend contracts. This is the MVP; it can ship alone.

---

## Phase 4: User Story 2 - Know who is signed in, and reach account settings (Priority: P2)

**Goal**: A `user_profiles` table, five new endpoints (`GET/PUT /users/me`, avatar
upload-url/confirm/delete, `POST /auth/change-password`), one new endpoint on `projects`
(`PATCH /projects/{id}`), and a Settings hub (account tab + project/workspace tab) with the
signed-in user's identity in the topbar.

**Independent Test**: Sign in, see identity next to Log out, open Settings, change password,
upload an avatar, rename a project as `PROJECT_MANAGER` — each independently verifiable per
`quickstart.md` §3-4.

### Tests for User Story 2

- [x] T021 [P] [US2] Integration test: `GET/PUT /users/me` round-trips display name, in
      `apps/api/tests/identity/test_user_profile.py`
- [x] T022 [P] [US2] Integration test: avatar upload-url → confirm → `GET /users/me` returns a
      presigned `avatar_url` → delete clears it, in `apps/api/tests/identity/test_avatar.py`
- [x] T023 [P] [US2] Integration test: `POST /auth/change-password` succeeds with correct current
      password and allows login with the new one; fails `invalid_current_password` with the
      wrong one; is rate-limited like login, in `apps/api/tests/identity/test_change_password.py`
- [x] T024 [P] [US2] **Correction, not new work**: `PATCH /projects/{project_id}` (rename) already
      exists — shipped in feature 004, not feature 023. Confirmed by reading
      `apps/api/src/agenith/projects/api/router.py:93` (`update_project`, `PROJECT_MANAGER`-gated)
      and `apps/api/tests/projects/test_tenant_isolation.py` (`test_project_member_without_manager_role_cannot_update_or_archive`
      → 403; `test_cross_org_access_denied_on_every_path` → 404) — the exact RBAC-negative-path
      coverage this task asked for already exists and passes. research.md's "Decision: Project
      rename mirrors the existing workspace-rename endpoint" was based on an incomplete grep
      during spec-writing and was wrong — corrected in research.md/data-model.md/contracts
      rather than silently building a duplicate endpoint. FR-008a is retracted.
- [x] T025 [P] [US2] Migration test: `0018_user_profiles` upgrades and downgrades cleanly
      (extends `apps/api/tests/test_migrations.py`'s existing convention)
- [x] T026 [P] [US2] Component test: Topbar shows display name/email and avatar/initials next to
      Log out, in `apps/web/tests/shell/topbar-identity.test.tsx`
- [x] T027 [P] [US2] Component test: Account settings tab changes password and shows the specific
      wrong-current-password error, in `apps/web/tests/settings/AccountSettings.test.tsx`
- [x] T028 [P] [US2] Component test: Project/workspace settings tab renames a project and the new
      name reflects in the topbar chip, in
      `apps/web/tests/settings/ProjectWorkspaceSettings.test.tsx`

### Implementation for User Story 2

- [x] T029 [US2] Write migration `apps/api/migrations/versions/0018_user_profiles.py` per
      `data-model.md` — additive `user_profiles` table, `user_id` PK/FK `ON DELETE CASCADE`
- [x] T030 [P] [US2] Add `UserProfile` domain entity in
      `apps/api/src/agenith/identity/domain/entities.py` (depends on T029)
- [x] T031 [P] [US2] Add `UserProfileModel` in `apps/api/src/agenith/identity/infrastructure/models.py`
      and `UserProfileRepository` (get-or-create-on-first-access semantics) in
      `apps/api/src/agenith/identity/infrastructure/repository.py` (depends on T029)
- [x] T032 [US2] Implement `apps/api/src/agenith/identity/application/get_profile.py` and
      `update_profile.py` (display name validation per `data-model.md`) (depends on T030, T031)
- [x] T033 [US2] Implement `apps/api/src/agenith/identity/application/upload_avatar.py`
      (presigned upload URL via the existing `StoragePort`, reusing spec 008's content-type/size
      validation) and `remove_avatar.py` (depends on T030, T031)
- [x] T034 [US2] Implement `apps/api/src/agenith/identity/application/change_password.py` —
      verifies current password hash, rehashes new password, rate-limited via the same mechanism
      as login (depends on T030, T031)
- [x] T035 [US2] Wire `GET/PUT /users/me`, `POST /users/me/avatar/upload-url`,
      `POST /users/me/avatar/confirm`, `DELETE /users/me/avatar`, `POST /auth/change-password`
      into `apps/api/src/agenith/identity/api/router.py` per `contracts/workspace-review-api.md`
      (depends on T032, T033, T034)
- [x] T036 [P] [US2] N/A — see T024. `apps/api/src/agenith/projects/application/update_project.py`
      (`UpdateProject`) already implements this, `PROJECT_MANAGER`-gated.
- [x] T037 [US2] N/A — see T024. `PATCH /projects/{project_id}` already wired in
      `apps/api/src/agenith/projects/api/router.py`.
- [x] T038 [P] [US2] Create `apps/web/src/features/settings/api/settingsClient.ts` — profile
      get/update, avatar upload/confirm/delete, change-password, project rename, workspace
      rename/archive (the last two call feature-003's existing endpoints, unchanged)
- [x] T039 [US2] Create `apps/web/src/features/settings/AccountSettings.tsx` — email (read-only),
      display name, avatar upload/remove, change-password form (depends on T038)
- [x] T040 [US2] Create `apps/web/src/features/settings/ProjectWorkspaceSettings.tsx` — project
      rename (visible only to `PROJECT_MANAGER`), workspace rename/archive (depends on T038)
- [x] T041 [US2] Update `apps/web/src/shell/routes.tsx`: set `Settings` to `available: true`
      (depends on T039, T040)
- [x] T042 [US2] Update `apps/web/src/shell/FeaturePage.tsx`: `/settings` renders a two-tab
      container (Account / Project & Workspace) hosting T039 and T040 (depends on T039, T040)
- [x] T043 [US2] Update `apps/web/src/shell/Topbar.tsx`: fetch `GET /users/me` once signed in,
      render display-name-or-email and avatar-or-initials next to Log out, linking to `/settings`
      (depends on T035)
- [x] T044 [P] [US2] Add `en-US`/`pt-BR` i18n keys for all Settings/topbar-identity strings
      (labels, validation errors, `invalid_current_password` message) in
      `apps/web/src/i18n/messages.ts`

**Checkpoint**: User Stories 1 and 2 both work independently. Settings and signed-in identity are
live on top of the navigation fixed in Phase 3.

---

## Phase 5: User Story 3 - A consistent, finished-looking interface (Priority: P3)

**Goal**: One documented minimum design system, applied and verified across every screen in the
product — old and new — at the product's supported desktop widths.

**Independent Test**: Full-screen inventory pass against `design-system.md`, at normal and
narrowest supported desktop width, confirming zero visibly broken layout (`quickstart.md` §5).

### Implementation for User Story 3

- [x] T045 [US3] Write `apps/web/src/design-system.md` — layout, sidebar, header, breadcrumbs/
      context chip, cards, tables, forms, buttons, modals, loading state, empty state, error
      state, each with the exact CSS class/token it maps to in the existing `tokens.css`/
      `shell.css`/`styles.css` (extends this session's redesign, per `research.md` — does not
      replace it)
- [x] T046 [US3] Add the missing primitives `design-system.md` documents but the codebase doesn't
      have yet (at minimum: a modal/dialog pattern, a table pattern, a loading-state pattern) to
      `apps/web/src/shell/shell.css` or a new shared stylesheet, since Boards/Files/Settings from
      Phases 3-4 need them and none existed before this feature
- [x] T047 [US3] Full-screen inventory: Overview, Brainstorm, Ideas, Boards, Tasks, Files,
      Integrations, Runs, Members, Settings, and the pre-auth login/register screens — each
      checked against `design-system.md` at the product's normal and narrowest supported desktop
      widths; fix any violation found directly (spacing, overlap, overflow, unstyled native
      control)
- [x] T048 [US3] Confirm every empty state and error state across the screens in T047 is styled
      (not a bare string) and distinguishes RBAC-denial from not-built-yet per FR-014

**Checkpoint**: All three user stories independently functional; the product is visually one
system.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [x] T049 [P] Run `ruff check` + `mypy` on every new/changed file under `apps/api/src/agenith/`
- [x] T050 [P] Run the full `apps/api` pytest suite — zero regressions
- [x] T051 [P] Run `npm run build` (tsc + vite build) and the full `apps/web` Vitest suite — zero
      regressions
- [x] T052 Write `specs/023-frontend-workspace-review/gap-inventory.md` (FR-015) — any capability
      documented in `docs/architecture/` or a prior spec that still has no frontend surface after
      this feature ships (e.g. mobile-only features, admin-only AI panels intentionally excluded
      per `research.md`), stated explicitly rather than silently deferred
- [x] T053 Update `docs/SESSION-RESUME.md` with this feature's outcome, per Constitution XX
- [x] T054 Run `quickstart.md` end-to-end against the running dev stack
      — validation record updated 2026-08-16: all six scenarios pass after feature 024 closed
      board/column/task authoring and Task-detail gaps; full API/web gates remain green.
      (`docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d`) and record which
      scenarios pass

**T045–T053 verification (2026-08-16)**: authenticated Chrome inventory covered all ten workspace
screens plus pre-auth at 1280×900 and 767×900 after the shared-state/layout fixes. `ruff`/`mypy`
passed; API passed 731/731 against a removed disposable database; web build and Vitest 111/111
passed. The design-system, gap inventory, and pt-BR session resume were written.

**T054 result**: 5 scenarios PASS; scenario 2 PARTIAL. The quickstart requires creating a board,
column, and task in the web UI, but T009–T013 specified and shipped only list/detail/aggregation/
movement. This mismatch is recorded in `quickstart.md` and `gap-inventory.md`; T054 remains open
instead of claiming a false pass.

---

## Dependencies & Execution Order

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Phase 1. Blocks every user story phase.
- **User Story 1 (Phase 3, P1)**: Depends on Phase 2. No dependency on US2/US3. This is the MVP.
- **User Story 2 (Phase 4, P2)**: Depends on Phase 2. Independent of US1's screens (different
  module), but T043 (topbar identity) is more meaningful once US1's navigation is already fixed —
  sequence after US1 in practice even though nothing technically blocks it.
- **User Story 3 (Phase 5, P3)**: Depends on screens existing to audit — genuinely sequenced
  after US1 and US2, not just by priority convention.
- **Polish (Phase 6)**: Depends on all desired user stories being complete.

### Parallel Opportunities

- T003-T008 (US1 tests) in parallel.
- T009 and T014 (independent API clients) in parallel; T010/T011/T012 depend on T009, T013
  depends on T012, T015 depends on T014.
- T021-T028 (US2 tests) in parallel.
- T030/T031 in parallel (depend only on T029); T036 in parallel with the identity-module chain
  (different module).
- T049-T051 (Polish verification) in parallel.

## Implementation Strategy

**MVP first**: Phases 1-3 (Setup, Foundational, User Story 1) ship the part of the complaint that
blocks any real validation — every promised module reachable and working. Stop and validate here
if needed.

**Incremental delivery**: Phase 4 (identity + Settings) and Phase 5 (visual consistency) each add
value on top without breaking Phase 3's screens — deployable independently per Constitution
XVII's backward-compatible-contracts principle (nothing in Phase 4/5 changes a Phase 3 contract).

## Phase 7: One listing pattern and real Settings

Added after a review of the running app found three page idioms coexisting (a table page, a grid
of Cards each holding a raw `<ul>`, and a bare stack with no page header) and `/ai-admin` acting
as a settings drawer while `/settings` held only two tabs. Presentation and information
architecture only — no endpoint, capability or approval rule changes.

### Shared primitives

- [x] T055 `src/ui/Button.tsx` rebuilt on `.ds-button*` classes. The inline `style` object could
  not express `:hover`, `:active` or `:disabled` at all, and an inline background outranks any
  rule a stylesheet adds later, so the button had no interaction feedback and no loading state.
  All seven states now live in `shell.css` against tokens; `tests/ui/button-tokens.test.tsx` and
  `button-theme-switch.test.tsx` rewritten to assert classes and stylesheet states.
- [x] T056 `src/ui/DataTable.tsx` — the listing surface extracted from the Projects screen:
  columns, row actions, skeleton rows while loading (not a spinner, so the table keeps its
  height), `EmptyState` when empty, `role="alert"` on error, and a required accessible caption.
- [x] T057 `src/ui/ListPage.tsx` — page header, primary action, status banner, table. One page
  shape for every listing screen.
- [x] T058 `src/ui/Tabs.tsx` — WAI-ARIA tab pattern with roving tabindex and arrow keys. The
  hand-rolled tablist in Settings emitted `role="tab"` with no `tabpanel`, no `aria-controls`
  and no keyboard support.
- [x] T059 `Dialog` gained `onSubmit`, making the dialog body the form. Screens were putting
  their `<form>` in `children` and the Save button in `actions`, which left the button outside
  the form it meant to submit: the Projects and Workspaces edit dialogs both shipped with a
  Save that did nothing. Covered by `tests/ui/Dialog.test.tsx`.

### Listing conversions

- [x] T060 Converted to `ListPage`: Projects (the reference), Boards, Ideas, Tasks, Files,
  Organizations, Workspaces. Create flows follow the Projects pattern — a header action opening
  a `Dialog`, replacing the permanently visible inline forms on Boards, Organizations and
  Workspaces.
- [x] T061 Converted to `DataTable`: project/organization/workspace member lists, my invitations
  (which had a table with no `<thead>` at all), access-governance invitations, notification
  inbox, approval inbox, SpecKit export history, agent catalog, agent runs, project memory,
  model catalog, repository links — all previously bare `<ul>` markup or divergent tables.
- [x] T062 `AgentsPage` gained a page header and Card sections; it was a bare stack of six
  panels and duplicated the AI usage report.
- [x] T063 Raw `<button>` replaced by `Button` across settings, boards, tasks and agents. The
  brainstorm canvas keeps its own compact controls — they are canvas affordances, not form
  buttons.

### Settings information architecture

- [x] T064 `features/ai-admin/` split into `features/ai/settings/` and `features/ai/usage/`;
  `tests/ai-admin/` moved to `tests/ai/`.
- [x] T065 Provider credentials, model catalog and pricing moved to Settings › Organization;
  the workspace model override to Settings › Workspace & project; the GitHub organization
  connection to `/integrations`, where repository linking already lived (the Integrations screen
  even carried a comment admitting the credential had been composed into the AI screen instead).
- [x] T066 `/ai-admin` became `/ai-usage` — "AI usage & cost" — holding only the usage dashboard
  and project usage report, which are reports, not settings. `/ai-admin` redirects.
- [x] T067 `SettingsPage` rebuilt on `Tabs`: Account | Organization | Workspace & project, with
  the active section in `?tab=` for deep linking. A caller without organization access sees an
  explanation of who to ask, not a 403 or a dead tab.
- [x] T068 `src/shell/useOrganizationId.ts` extracted — three screens each carried their own
  copy of the workspace→organization lookup.

### Quality

- [x] T069 Anti-pattern scan clean (`detect.mjs`, 6 findings → 0): status/alert side stripes
  replaced with tinted backgrounds plus full borders, the 3px accent edge removed from rounded
  dialog and auth panels, and the sidebar collapse now animates a grid track instead of the
  sidebar's own `width`.
- [x] T070 `--color-warning` darkened to `#96571c` in the light theme: at `#c1742f` it scored
  3.62:1 on white, below the 4.5:1 WCAG AA minimum for text. Found by rewriting
  `tests/theme/tokens.test.ts` to parse `tokens.css` — it had hard-coded the hex values inline,
  so it asserted arithmetic rather than the shipped palette, and three of its cases
  (`expect([...]).toBeDefined()`) could never fail.
- [x] T071 `tests/i18n/error-code-coverage.test.ts` added: every `AuthErrorCode` must resolve to
  real copy in both locales. `getErrorMessageKey` silently degraded `invalid_current_password`,
  `last_active_owner` and `confirmation_mismatch` to the generic message even though all three
  already had translations.
