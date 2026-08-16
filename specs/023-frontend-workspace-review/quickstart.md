# Quickstart: Workspace Navigation & Visual Structural Review

Validation scenarios for this feature once implemented. Assumes the stack is up
(`docker compose -f docker-compose.yml -f docker-compose.dev.yml up -d`) and a signed-in user
with an existing project (see `specs/023-frontend-workspace-review/contracts/` for endpoint
shapes, `data-model.md` for the new `UserProfile` entity).

## 1. Navigation matches reality (FR-001, FR-002, FR-010, SC-002)

1. Sign in, open a project you're a member of.
2. Click every item in the project navigation.
3. **Expect**: Boards, Tasks, Files, Integrations, Runs, Ideas, Brainstorm, Members, Overview,
   Settings each open a working screen with real data (or a real empty state) — never a blank
   page. `AI` no longer appears as its own item.
4. **Expect**: no item claims "available" without a working screen behind it (cross-check against
   `apps/web/src/shell/routes.tsx`'s `NAV_ITEMS`).

## 2. Boards/Tasks/Files work end-to-end (FR-003, FR-004, FR-006, SC-001)

1. From Boards, create a board, add a column, add a task, move it between columns.
2. From Files, upload a file, confirm it appears in the list, download it, delete it.
3. **Expect**: every action round-trips against the existing spec 007/008 API — no new backend
   behavior, only new screens driving it.

## 3. Signed-in identity and account settings (FR-008, FR-009, FR-009a, SC-005)

1. Look at the topbar next to "Log out" — **expect** to see your display name (or email if unset)
   and, if you've uploaded one, your avatar.
2. Open Settings → Account. Upload an avatar image; **expect** it to appear in the topbar after
   refresh.
3. Change your password (current + new). Log out, log back in with the new password —
   **expect** success. Try the old password — **expect** `invalid_credentials`.
4. Attempt a password change with the wrong current password — **expect**
   `invalid_current_password`, distinct from any other error on the screen.

## 4. Project/workspace settings (FR-008, Clarifications)

1. Open Settings → Project (as a `PROJECT_MANAGER`). Rename the project.
2. **Expect**: the new name appears immediately in the topbar's project chip and the project
   switcher.
3. As a non-`PROJECT_MANAGER` project member, attempt the same rename — **expect** a 403 surfaced
   as a clear "you don't have access to this" message (FR-014), not a silent failure.

## 5. Visual consistency pass (FR-011, FR-012, FR-013, SC-003, SC-004)

1. Walk every screen in the app (the ones above, plus Ideas/Brainstorm/Members/Overview/Runs) at
   your normal desktop width, then at the narrowest width feature 005's responsive breakpoint
   supports.
2. **Expect**: consistent spacing/typography/card/button treatment per `design-system.md`; no
   overlapping or overflowing elements; every loading/empty/error state is styled, not a bare
   string.

## 6. Gap inventory (FR-015)

1. Read the written inventory this feature produces (in `tasks.md`'s audit phase or a dedicated
   note) of any architecture/spec-documented capability still missing a frontend surface after
   this feature ships.
2. **Expect**: the list is explicit — nothing silently deferred without being named.

## Validation record — 2026-08-16

1. **PASS** — authenticated Chrome pass over all ten `NAV_ITEMS`; direct refresh of `/boards`,
   `/tasks`, and `/files` returned the SPA while `/boards/{uuid}` still reached the API.
2. **PASS (completed by feature 024)** — authenticated UI created Board → column → Task, opened
   and edited Task detail, then hard-refreshed the persisted route. Component/API suites cover
   column editing/WIP/deletion, checklist, comments, dependencies, movement and file lifecycle.
3. **PASS** — signed-in identity, profile/avatar lifecycle, password success/wrong-password paths
   covered by live authenticated rendering plus API/component tests.
4. **PASS** — manager rename and denied-member presentation covered by authenticated rendering,
   RBAC API tests, and Settings component tests.
5. **PASS** — Chrome screenshots captured for Overview, Brainstorm, Ideas, Boards, Tasks, Files,
   Integrations, Runs, Members, and Settings at 1280×900 and 767×900; pre-auth checked at both
   widths. No overlap/page-width overflow remained after the T047 fixes.
6. **PASS** — `gap-inventory.md` exists and names all gaps found during implementation/audit.
