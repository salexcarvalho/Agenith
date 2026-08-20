# Tasks: Product Convergence and Complete User Journeys

**Input**: `spec.md`, `plan.md`; prior specs 001–023 are authoritative dependencies.

## Phase 1 — Evidence baseline

- [x] T001 Record the cross-spec task/route/component audit that motivated this feature in
      `spec.md` and preserve prior open tasks rather than rewriting their history.
- [x] T002 Add route-reachability tests proving every available nav item renders more than a title.
      — every shipped NAV_ITEMS path must have an explicit FeaturePage composition; the generic
      heading-only fallback remains limited to future unavailable entries.

## Phase 2 — Project core (US1)

- [x] T003 [US1] Implement data-backed `ProjectOverview` with summary counts and next actions.
      — board/task counts and links are loaded from existing project-scoped clients; component test
      waits for the data state rather than accepting the heading-only intermediate render.
- [x] T004 [US1] Extend boards client and tests for create-board and column management contracts.
      — create/update/delete clients use spec 007's existing routes; add-column behavior is covered
      in the BoardDetail contract mock/component test.
- [x] T005 [US1] Add create-board UI with RBAC/error/empty/loading states.
      — empty project can create its first board; loading, empty and mutation denial are distinct.
- [x] T006 [US1] Add column create/edit/WIP/delete UI to Board detail.
      — each column exposes persisted name/WIP editing plus guarded deletion; component contract
      test covers add, rename and WIP update.
- [x] T007 [US1] Extend tasks client and tests for create/get/update/checklist/comments/dependencies/activity.
      — added the missing membership-protected list contracts plus typed web client; backend
      integration tests cover positive and non-enumerating outsider paths.
- [x] T008 [US1] Add task creation to Board detail.
      — a task can be created into a selected column and immediately appears as a detail link;
      component contract test covers empty-board → column → task.
- [x] T009 [US1] Add `/tasks/:taskId` complete task detail and link all task lists/cards to it.
      — detail/edit, checklist, comments, dependencies and activity are refresh-safe and composed
      in one route; board cards and project task list link to it.
- [x] T010 [US1] Integrate task-scoped GitHub review/status into task detail.
      — existing human-editable draft and source-of-truth status components are now composed in
      `/tasks/:taskId`; submission refreshes the complete task journey.
- [x] T011 [US1] Run project-core component, API, browser and narrow-width E2E scenarios.
      — authenticated Chrome created Board → column → Task through UI, edited the Task, and hard
      refreshed its persisted detail. This exposed and fixed HTML-navigation/API proxy collisions
      for both `/boards/:id` and `/tasks/:id`; focused web/API tests and builds pass.

## Phase 3 — Decisions and communication (US2)

- [x] T012 [US2] Add reachable Approval inbox/detail/history route and navigation.
      — project request list links to a dedicated refresh-safe detail route showing action context
      and complete decision history; pending requests retain rationale/decision actions.
- [x] T013 [US2] Add correctly scoped Approval policy administration route.
      — project-scoped policy matrix is composed beside inbox and remains server capability-gated.
- [x] T014 [US2] Add Notification inbox/unread entry/preferences route and navigation.
      — account-scoped inbox/unread filter and preferences now share a reachable shell page.
- [x] T015 [US2] Verify approval audit, self-approval denial and notification preference E2E.
      — complete HTTP/database integration suite verifies decision audit and self-approval denial;
      web inbox/decision/preference contracts pass in the reachable compositions.

## Phase 4 — SpecKit and governed AI (US3)

- [x] T016 [US3] Compose ContextBuilder, DraftAssistance, ExportReview and ExportHistory in routes.
      — one project-scoped route now preserves explicit suggestion decisions and approval-gated exports.
- [x] T017 [US3] Add organization AI administration route for providers/models/pricing/overrides/usage.
      — a membership-protected workspace resolver supplies organization scope; administrative
      mutations remain capability-gated by the server.
- [x] T018 [US3] Add run history selection and RunTimeline to Runs.
      — reachable Runs already lists selectable project runs and renders request, steps, artifacts,
      context and outcome through RunTimeline.
- [x] T019 [US3] Verify accept/decline, approval and cost labeling end to end.
      — API suggestion/export/approval/usage tests plus reachable web accept/decline, export and
      estimated-cost component tests pass; no suggestion is merged without explicit action.

## Phase 5 — GitHub (US4)

- [x] T020 [US4] Resolve organization context and expose OWNER-only ConnectionPanel.
      — organization context resolves from the selected workspace; the connection is refresh-safe,
      masked and protected by the existing OWNER-only server capability.
- [x] T021 [US4] Complete repository, draft, approval, creation and status journey.
      — project repository linking remains in Integrations while editable draft, approval outcome,
      creation and source-of-truth status are composed in Task detail.
- [x] T022 [US4] Verify masked credentials, failure recovery and source-of-truth behavior E2E.
      — integration tests cover encrypted/masked credentials and adapter failure recovery; web
      tests prove raw tokens never render and task status retains Agenith source-of-truth copy.

## Phase 6 — Mobile (US5)

- [x] T023 [US5] Replace all hardcoded user-facing mobile copy with en-US/pt-BR messages.
      — screens, mutation denials, empty states, action sheets and AI controls use the shared
      catalog; a source scan finds no literal placeholders or Text-node copy.
- [x] T024 [US5] Replace placeholder deep-link segments with resolved real tenancy/board context.
      — push navigation now resolves Project → Workspace → Organization and Task → Board through
      authenticated contracts, fails closed on stale access and never emits `_` route segments.
- [x] T025 [US5] Run mobile suites plus both-locale/theme/device navigation validation.
      — TypeScript passes and all 62 Jest tests pass, including en-US/pt-BR fallback/rendering,
      light/dark/system theme, tenancy navigation and resolved notification destinations.

## Phase 7 — Completion evidence (US6)

- [x] T026 [US6] Execute and record every outstanding quickstart from specs 004–023.
      — `validation-matrix.md` records pass/automated-pass/partial evidence for every spec and
      keeps external/manual gaps explicitly open rather than converting test coverage into fiction.
- [ ] T027 [US6] Complete feature 022 backup/release/security/rollback drills.
      — 2026-08-20: clean-install e rollback-sem-rebuild executados e aprovados localmente
      (specs/022-.../drill-evidence-2026-08-20.md); resta apenas o publish real ao ghcr.io,
      que exige um humano empurrar a tag vX.Y.Z (dispara release.yml + gates).
- [x] T028 [US6] Run API/web/mobile full quality gates and security/RBAC review.
      — API 735/735, Ruff, mypy; web build 131/131; mobile typecheck 62/62; scan/release 15/15.
      RBAC/non-enumeration, credential masking and human-approval tests are included in those gates.
- [x] T029 [US6] Update prior task notes and spec statuses only where all evidence passes.
      — feature 023 quickstart/T054 and resolved gap inventory were updated; specs with only
      automated or partial evidence deliberately remain Draft and their old quickstart tasks open.
- [X] T030 [US6] Run final authenticated visual inventory and human acceptance handoff.
      — 2026-08-20: inventário autenticado executado via Playwright (10 telas, 2 locales,
      claro+escuro, responsivo; ver visual-inventory-2026-08-20.md). Aceitação humana =
      revisão dos PRs #2–#13.

## Phase 8 — Post-audit membership management

- [x] T031 Add member access editing and removal to the Members list.
      — Project Managers can change role/approver through the existing audited PATCH contract and
      revoke project access after an explicit modal confirmation. The UI states clearly that this
      does not delete the person's account; unsupported account deactivation/deletion was not faked.
- [x] T032 Restore Organization ADMIN role-management capability and expose organization users.
      — FR-002/spec 004 says OWNER or ADMIN can change organization roles, while the matrix had
      accidentally omitted ADMIN. The corrected capability now protects a scoped organization
      roster/editor; ordinary members receive a distinct forbidden state.
- [x] T033 Audit every API family against reachable frontend journeys and expose access governance.
      — `api-frontend-parity.md` classifies all 133 route declarations as web, mobile, internal,
      partial or missing. Project invitation proposal/decision/cancel and organization-scoped
      authorization audit are now reachable in Members; unsupported account deletion and tenancy
      gaps remain explicit instead of being represented by misleading controls.
- [x] T034 Expose persistent project selection in the authenticated shell.
      — every project returned by the RBAC-scoped switcher is selectable from the top bar; the
      selected ID is persisted and synchronized across feature hooks, replacing the prior hidden
      first-project selection behavior.
- [x] T035 Add organization/workspace/project management journeys to Settings.
      — the existing RBAC-scoped create/list contracts now have reachable web forms, context
      selection and localized success/error states; project creation selects the new project.
- [x] T036 Add the missing workspace member list contract and read-only roster.
      — workspace members are now returned only within an organization-membership scope and are
      rendered separately from organization and project access; role mutation remains server-RBAC
      protected and is not exposed as an unsafe guessed action.
