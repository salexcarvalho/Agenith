# Tasks: i18n, Theme & Design System

**Input**: Design documents from `/specs/005-i18n-theme-design-system/`
**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/preferences-api.md](contracts/preferences-api.md)

**Tests**: Included — plan.md's Testing Strategy requires 7 scenarios covering locale switching,
persistence, fallback, user-content protection, live system-theme tracking, keyboard accessibility,
and hardcoded-string scanning. First frontend test suite in the repo (Vitest + React Testing
Library). Not optional for this feature.

**Organization**: Tasks grouped by user story (US1–US4, per spec.md priorities P1/P1/P2/P2) for
independent implementation/testing.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1/US2/US3/US4, or blank for Setup/Foundational/Polish

## Path Conventions

Frontend: `apps/web/src/{i18n,theme,shell,ui,preferences}/`, tests in `apps/web/tests/`. Backend:
extends `apps/api/src/agenith/identity/{domain,infrastructure,application,api}/` (research.md
Decision 4 — no new module), tests in `apps/api/tests/identity/`.

---

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Add new dependencies and first frontend test tooling.

- [X] T001 Add `react-router` to `apps/web/package.json` dependencies (research.md Decision 3).
- [X] T002 [P] Add `vitest`, `@testing-library/react`, `@testing-library/user-event`, `jsdom` to `apps/web/package.json` devDependencies and a `vitest.config.ts` wired to the existing `vite.config.ts` (research.md Decision 5).
- [X] T003 [P] Create `apps/web/tests/{i18n,theme,shell}/` test directories.

**Checkpoint**: Dependencies installed, test runner functional (`npm run test` executes with zero tests).

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: Consolidated translation catalog, design tokens, context providers, and backend
`UserPreference` persistence — every user story depends on these existing first.

**⚠️ CRITICAL**: Blocks all of Phase 3–6.

- [X] T004 Consolidate `apps/web/src/i18n/messages.ts` (001's shell keys) and `apps/web/src/auth/i18n/messages.ts` (002's auth keys) into one merged catalog at `apps/web/src/i18n/messages.ts`; delete `apps/web/src/auth/i18n/messages.ts` (FR-013 consolidation).
- [X] T005 Update `apps/web/src/auth/AuthShell.tsx` and any other consumer of the old `authMessages` import to read from the consolidated catalog (T004) instead (depends on T004).
- [X] T006 Implement `apps/web/src/i18n/messages.ts`'s lookup helper with FR-005 fallback (non-default locale missing key → default locale value; default locale itself is expected complete, not a runtime fallback case per spec.md's FR-005 resolution).
- [X] T007 [P] Implement `apps/web/src/theme/tokens.css` — design tokens as CSS custom properties on `:root` (light) and `:root[data-theme="dark"]` per data-model.md's token categories, WCAG 2.1 AA contrast-checked pairings.
- [X] T008 [P] Implement `apps/web/src/i18n/LocaleProvider.tsx` — React context wrapping the extended `useLocale` (browser-detection default per FR-003, unauthenticated = session-scoped only).
- [X] T009 [P] Implement `apps/web/src/theme/ThemeProvider.tsx` — React context wrapping the extended `useTheme` (system-default per FR-006, live OS-change tracking when mode=system per FR-007, unauthenticated = session-scoped per FR-008).
- [X] T010 Add `UserPreference` ORM model to `apps/api/src/agenith/identity/infrastructure/models.py` per data-model.md (locale/theme enums, unique `user_id`).
- [X] T011 Generate the Alembic migration `apps/api/migrations/versions/<rev>_user_preferences.py` creating the `UserPreference` table (depends on T010).
- [X] T012 [P] Add `UserPreference` dataclass to `apps/api/src/agenith/identity/domain/entities.py` (Constitution VII, no SQLAlchemy import).
- [X] T013 Extend `apps/api/src/agenith/identity/infrastructure/repository.py` — `get_preferences(user_id)` (returns defaults if no row), `upsert_preferences(user_id, locale?, theme?)` (lazy creation per data-model.md) (depends on T010, T012).
- [X] T014 Implement `apps/web/src/preferences/api/preferencesClient.ts` — calls `GET`/`PUT /users/me/preferences`, and `apps/web/src/preferences/usePreferences.ts` combining locale+theme persistence, wired into T008/T009's providers (depends on T008, T009).

### Foundational tests

- [X] T015 [P] Unit test: catalog fallback resolves missing non-default-locale keys to the default locale's value — `apps/web/tests/i18n/messages.test.ts` (FR-005).
- [X] T016 [P] Unit test: token pairings used in tokens.css meet WCAG 2.1 AA contrast — `apps/web/tests/theme/tokens.test.ts` (a representative programmatic contrast check, not manual).
- [X] T017 [P] Backend test: `get_preferences`/`upsert_preferences` repository methods — default values when no row exists, lazy creation on first write — `apps/api/tests/identity/test_preferences_repository.py`.
- [X] T018 Migration test in `apps/api/tests/test_migrations.py` (extends 002-004's pattern) asserting `UserPreference` table + unique index exist, downgrade cleanly reverses (depends on T011).

**Checkpoint**: Foundation ready — catalog consolidated, tokens defined, providers and backend
persistence testable in isolation, user story implementation can begin.

---

## Phase 3: User Story 1 - User switches interface language without losing context (Priority: P1) 🎯 MVP

**Goal**: Immediate, persisted, context-preserving language switching (FR-001–FR-005).

**Independent Test**: Switch language on any screen; 100% of visible system text updates
immediately with no navigation state lost; preference persists across sessions.

### Tests for User Story 1 ⚠️

- [X] T019 [P] [US1] Component test: switching locale via `LocaleProvider` re-renders all consuming text without unmounting the tree (no navigation state loss) — `apps/web/tests/i18n/locale-switch.test.tsx`.
- [X] T020 [P] [US1] Component test: a newly loaded app with no saved preference applies browser-language detection with the FR-003 default fallback — `apps/web/tests/i18n/locale-default.test.tsx`.
- [X] T021 [P] [US1] Integration test: an authenticated user's locale preference persists across a simulated reload (mocked `GET /users/me/preferences` returning the previously set value) — `apps/web/tests/i18n/locale-persistence.test.tsx`.
- [X] T022 [P] [US1] Component test: user-generated content (e.g., a Project name matching a translation key string) is never altered by a locale switch (FR-004) — `apps/web/tests/i18n/user-content-protection.test.tsx`.
- [X] T023 [P] [US1] Integration test: unauthenticated visitor's locale choice is session-scoped only (no persistence call attempted) per FR-003's unauthenticated handling — `apps/web/tests/i18n/locale-unauthenticated.test.tsx`.

### Implementation for User Story 1

- [X] T024 [US1] Wire `LocaleProvider` (T008) into `apps/web/src/main.tsx`, replacing the current inline `useLocale()` call in `App` (depends on T008).
- [X] T025 [US1] Implement the language-switcher UI control (consuming `LocaleProvider`), calling `usePreferences` (T014) to persist on change when authenticated, session-only otherwise (depends on T014, T024).
- [X] T026 [US1] Add `GET /users/me/preferences` and `PUT /users/me/preferences` routes to `apps/api/src/agenith/identity/api/router.py` per contracts/preferences-api.md, wired to T013 (depends on T013).

**Checkpoint**: User Story 1 independently functional — language switching + persistence complete
and tested.

---

## Phase 4: User Story 2 - User switches between light, dark, and system theme (Priority: P1) 🎯 MVP

**Goal**: Theme switching with correct system-follow semantics and accessible focus states
(FR-006–FR-008, FR-012 focus-visibility portion).

**Independent Test**: Switch between light/dark/system; system mode follows OS changes live,
explicit selection does not; focus indicators visible in both themes.

### Tests for User Story 2 ⚠️

- [X] T027 [P] [US2] Component test: no saved preference → app defaults to following `prefers-color-scheme` (FR-006) — `apps/web/tests/theme/theme-default.test.tsx`.
- [X] T028 [P] [US2] Component test: explicit "Dark" selection persists through a simulated OS `prefers-color-scheme` change event (FR-007) — `apps/web/tests/theme/theme-explicit.test.tsx`.
- [X] T029 [P] [US2] Component test: "System" mode reflects a simulated OS theme-change event live, no reload (FR-007) — `apps/web/tests/theme/theme-system-live.test.tsx`.
- [X] T030 [P] [US2] Integration test: authenticated user's theme preference persists across a simulated reload — `apps/web/tests/theme/theme-persistence.test.tsx`.
- [X] T031 [P] [US2] Accessibility test: every interactive element in a rendered sample (button, nav link, input) shows a visible focus indicator meeting the WCAG 2.1 AA 3:1 ratio in both themes (FR-012) — `apps/web/tests/theme/focus-visibility.test.tsx`.

### Implementation for User Story 2

- [X] T032 [US2] Wire `ThemeProvider` (T009) into `apps/web/src/main.tsx`, replacing the current inline `useTheme()` call in `App` (depends on T009).
- [X] T033 [US2] Implement the theme-switcher UI control (light/dark/system 3-way choice, not the current 001 placeholder's binary toggle), calling `usePreferences` (T014) to persist when authenticated (depends on T014, T032).
- [X] T034 [US2] Add `:focus-visible` styles to `tokens.css` (T007) using `--color-focus-ring`, applied consistently across shell and primitive components (depends on T007).

**Checkpoint**: User Stories 1 AND 2 independently functional — the two Constitution-mandated
baseline requirements (XIII, XIV) are complete and tested. MVP reached.

---

## Phase 5: User Story 4 - Design tokens ensure visual consistency across new components (Priority: P2)

**Goal**: One reference primitive proving the token-consumption pattern (FR-009).

**Independent Test**: Build one primitive from tokens only; confirm it updates appearance on theme
change with zero component-level code change.

### Tests for User Story 4 ⚠️

- [X] T035 [P] [US4] Component test: `Button` primitive's computed styles resolve from `tokens.css` custom properties (not literal hardcoded values) — `apps/web/tests/ui/button-tokens.test.tsx`.
- [X] T036 [P] [US4] Component test: `Button` primitive's appearance changes correctly when `data-theme` toggles, with no re-render of the component's own style logic (pure CSS variable resolution) — `apps/web/tests/ui/button-theme-switch.test.tsx`.

### Implementation for User Story 4

- [X] T037 [US4] Implement `apps/web/src/ui/Button.tsx` — the reference primitive built entirely from `tokens.css` custom properties, no hardcoded colors/spacing (depends on T007).

**Checkpoint**: User Story 4 independently functional — token pattern proven with a real
consuming component.

---

## Phase 6: User Story 3 - User navigates the application shell across Organization/Workspace/Project context (Priority: P2)

**Goal**: Sidebar/topbar shell with PRD §5 nav items, responsive desktop/tablet, keyboard-navigable
(FR-010, FR-011, FR-012 tab-order portion).

**Independent Test**: A user with Project access loads the app; sidebar/topbar show correct tenancy
context and all PRD §5 nav items, reachable at desktop and tablet widths.

### Tests for User Story 3 ⚠️

- [X] T038 [P] [US3] Component test: `AppShell` renders all 11 PRD §5 navigation items with correct translation-catalog-sourced labels (not hardcoded strings) — `apps/web/tests/shell/nav-items.test.tsx`.
- [X] T039 [P] [US3] Component test: nav items for unimplemented features (e.g., Boards, Tasks) render with a visible "not yet available" indicator, not a broken link (FR-011) — `apps/web/tests/shell/nav-availability.test.tsx`.
- [X] T040 [P] [US3] Component test: `AppShell` at a tablet-width viewport adapts layout (collapsible sidebar) while every nav item remains reachable — `apps/web/tests/shell/responsive.test.tsx`.
- [X] T041 [P] [US3] Accessibility test: tabbing through `AppShell` reaches every nav item in an order matching visual layout, each with visible focus (FR-012 tab-order) — `apps/web/tests/shell/keyboard-nav.test.tsx`.
- [X] T042 [P] [US3] Static scan test: no literal string JSX children in `shell/` components outside the translation catalog (SC-003) — `apps/web/tests/shell/no-hardcoded-strings.test.ts`.

### Implementation for User Story 3

- [X] T043 [US3] Implement `apps/web/src/shell/routes.tsx` — static `NavItem[]` config per data-model.md (PRD §5's 11 items, `available` flags reflecting actual roadmap state — Overview/Members available now via 003/004 data, Brainstorm/Ideas/Boards/Tasks/AI/Runs/Integrations/Files marked unavailable until their respective features ship).
- [X] T044 [US3] Implement `apps/web/src/shell/Sidebar.tsx` and `apps/web/src/shell/Topbar.tsx` — render `NavItem[]` (T043) via `react-router` `Link`s, topbar shows current Organization/Workspace/Project context (consumes 003's `GET /organizations`/`GET /workspaces`/`GET /projects/switcher`) (depends on T001, T043).
- [X] T045 [US3] Implement `apps/web/src/shell/AppShell.tsx` — composes Sidebar/Topbar/routed content area, responsive breakpoint at ~768px (data-model.md), applies `tokens.css` (T007) (depends on T007, T044).
- [X] T046 [US3] Update `apps/web/src/main.tsx` to wrap `App` in a `react-router` `BrowserRouter` and render `AppShell` as the authenticated-route layout (depends on T001, T045).

**Checkpoint**: All 4 user stories independently functional — full i18n/theme/shell/token system
complete and tested.

---

## Phase 7: Polish & Cross-Cutting Concerns

**Purpose**: Improvements that affect multiple user stories.

- [X] T047 Run `eslint`/`tsc --noEmit` (or equivalent web lint/typecheck) and `ruff`/`mypy` for the backend addition, fix findings.
- [X] T048 Run quickstart.md validation end-to-end against `make dev-up` (all 4 scenario groups).
      API-observable half (locale/theme persistence, defaults, validation, auth requirement) run
      as `scripts/validate/check_005_i18n_theme.py`: 14/14 pass. Client-only scenarios (live
      re-render, no reload, OS-theme following, focus ring, tablet layout, nav completeness, CSS
      var resolution) verified manually with a live browser against the running stack — a real
      registration → verification → login → language switch → theme switch → tablet resize pass.
      Two real defects found and fixed, not spec issues:
      1. The registration screen was unreachable from the app — `AuthShell`'s `View` union never
         included `'register'`, so `register()` (api client) and the `registerTitle`/
         `registerSubmit`/`registerSuccess` i18n keys existed but nothing rendered them or linked
         to them from the login screen. No user could create an account through the Web UI at
         all (confirmed via a fresh browser session hitting a dead end at login). This is a 002
         defect (SC-005/FR-020 require the registration screen to exist and be translated), found
         while exercising 005's shell live. Fixed in `apps/web/src/auth/AuthShell.tsx` (register
         view + login↔register links) with new i18n keys `authNoAccountLink`/`authHaveAccountLink`
         in both locales, and regression test `apps/web/tests/auth/AuthShellRegistration.test.tsx`.
      2. `IdeasList`, `TasksList`, `FilesList` and `ProjectsPage` computed their `loading` prop as
         `status !== 'ready'` (or equivalent), which stays `true` forever once `useTenancyContext`
         settles into `'empty'` (a user with zero accessible Projects) — the DataTable skeleton
         never resolved to the `empty` state that was already correctly wired (message text and
         all) but unreachable. A brand-new user landing on any of these four screens saw a
         permanent fake-loading skeleton instead of the "no project selected" guidance every
         other converted screen (SpecKit, Approvals, Overview, Members) already showed correctly.
         Fixed by scoping `loading` to `status === 'loading' || (status === 'ready' && loading)`
         in all four files; verified live (skeleton → correct empty state on reload) and via the
         existing suites (`npm test`: 245/245, `tsc --noEmit` clean).
- [X] T049 [P] Confirm `apps/web/src/auth/i18n/` is fully removed (no leftover file) and no import references it (FR-013 verification).

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: No dependencies.
- **Foundational (Phase 2)**: Depends on Setup — BLOCKS all user stories (catalog, tokens,
  providers, backend persistence every story's UI calls into).
- **User Stories (Phase 3–6)**: All depend on Foundational completion.
  - US1 (Phase 3) and US2 (Phase 4) have no dependency on each other — both consume Foundational
    providers independently and can be staffed in parallel.
  - US4 (Phase 5) only needs `tokens.css` (Foundational) — independent of US1/US2/US3, sequenced
    early since it's small and other work doesn't block it.
  - US3 (Phase 6) is sequenced last because `AppShell` (T045) composes the theme tokens (US4) for
    styling and benefits from the language-switcher/theme-switcher controls (US1/US2) already
    existing to place in the topbar, though it does not have a hard code dependency on their route
    wiring.
- **Polish (Phase 7)**: Depends on all 4 user stories being complete.

### Within Each User Story

- Tests MUST be written and FAIL before implementation.
- Providers/tokens (Foundational) before consuming components.
- Component implementation before route wiring.
- Story complete before moving to next priority.

### Parallel opportunities

- Foundational tasks T007–T009 (tokens, LocaleProvider, ThemeProvider) run in parallel; T012–T013
  (backend) run in parallel with the frontend foundational tasks.
- All [P]-marked test tasks within a user story phase run in parallel.
- US1 and US2 can be staffed fully in parallel once Foundational is done.

---

## Implementation Strategy

### MVP First (User Stories 1 + 2)

1. Complete Phase 1: Setup.
2. Complete Phase 2: Foundational (CRITICAL — blocks all stories).
3. Complete Phase 3: User Story 1 (language switching).
4. Complete Phase 4: User Story 2 (theme switching) — together these deliver the two
   Constitution-mandated baseline requirements (XIII, XIV) that every later UI feature depends on.
5. **STOP and VALIDATE**: quickstart.md scenarios 1–2 pass independently.

### Incremental Delivery

1. Setup + Foundational → foundation ready.
2. US1 → test independently (language switching + persistence).
3. US2 → test independently (theme switching + accessibility) — MVP reached.
4. US4 → test independently (token pattern proven).
5. US3 → test independently (full navigable shell) — full feature complete.
