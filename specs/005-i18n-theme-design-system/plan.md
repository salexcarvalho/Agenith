# Implementation Plan: i18n, Theme & Design System

**Branch**: `005-i18n-theme-design-system` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/005-i18n-theme-design-system/spec.md`

## Summary

Replaces 001's placeholder i18n/theme scaffold (`apps/web/src/i18n/messages.ts`,
`useLocale.ts`, `useTheme.ts` — a hardcoded 6-key table with no persistence) and consolidates
002's separately-duplicated `apps/web/src/auth/i18n/messages.ts` into one real translation catalog,
adds server-persisted user preferences (locale/theme), a CSS-custom-property-based design token
system, one reference primitive component, and the sidebar/topbar application shell rendering PRD
§5's Project navigation list. No routing exists yet in the web app (single `App` component) — this
feature introduces client-side routing as a prerequisite for a real navigation shell.

## Technical Context

**Language/Version**: TypeScript 5.8 (web, unchanged), React 19 (unchanged). Backend: Python 3.13
(one small addition — a `UserPreference` persistence endpoint in the `identity` module).

**Primary Dependencies**: New web dependencies (all first-time additions to `apps/web/package.json`,
currently only `vite`/`react`/`react-dom`/`typescript`):
- `react-router` — client-side routing, needed for the shell's navigation items to be real routes
  (none exists today; `App` is a single component).
- i18n: no new library — the existing hand-rolled `messages`/`useLocale` pattern from 001 is
  extended (merged catalog, added persistence), not replaced with `react-intl`/`i18next`. Rationale
  in research.md.
- No CSS framework added — design tokens implemented as CSS custom properties (`:root` variables),
  no Tailwind/styled-components. Rationale in research.md.

Backend: no new dependency — `UserPreference` reuses `apps/api`'s existing FastAPI/SQLAlchemy/
Alembic stack.

**Storage**: PostgreSQL — one new small table `UserPreference` (locale, theme, user_id FK). No
Redis usage (preferences are not ephemeral/async).

**Testing**: Vitest + React Testing Library for web (first frontend test setup in the repo — 001/
002/003/004 had no web tests yet, only backend pytest). pytest for the new backend endpoint,
following 002/003's established pattern.

**Target Platform**: Browser (desktop + tablet viewports), served via the existing Vite dev
server/Docker Compose setup.

**Project Type**: Web application — frontend-heavy this time, plus one small backend addition.

**Performance Goals**: Theme/language switch MUST feel instant (no network round-trip required for
the switch itself — persistence is fire-and-forget in the background); no specific latency budget
beyond that, consistent with 001-004's lack of a stated performance target for non-hot-path UI.

**Constraints**: FR-002 requires language switch with zero page reload; FR-007 requires live OS
theme-change reflection when "system" is selected — both imply client-side reactive state, not
server-round-trip-per-toggle.

**Scale/Scope**: 1 new backend table + endpoint; consolidation of 2 existing duplicate i18n message
tables into 1 catalog; new design-token CSS file; 1 reference primitive component; router
introduction; sidebar/topbar shell component tree.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | No new product/security/RBAC decision required beyond what spec.md already resolved via reasonable defaults (Assumptions) |
| III | Human-in-the-loop is a domain primitive | N/A | No AI/approval concern in this feature |
| IV | Tenant and project isolation | Pass | `UserPreference` is scoped strictly to the authenticated user (1:1), no cross-tenant read path introduced |
| V | API-first architecture | Pass | Preference persistence goes through a real `apps/api` endpoint, not a client-only local store, so Mobile (018+) can reuse the same contract later |
| VI | Modular monolith before microservices | Pass | `UserPreference` lives in the existing `identity` module (it's account-scoped user data, not a new domain), no new backend module |
| VII | Domain rules do not depend on vendors | Pass | No vendor SDK; router/i18n choices are plain libraries, not vendor lock-in |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | `UserPreference` table via Alembic migration |
| XI | Security by default | Pass | Preference endpoint requires `get_current_session`, same as every other 002+ authenticated endpoint; no secret/sensitive data involved |
| XII | Auditability and traceability | N/A | Preference changes are not "sensitive mutations" per Constitution XII's own framing (not security/approval/AI/integration actions) — no audit event needed, consistent with 003's research.md reasoning for non-sensitive CRUD |
| XIII | i18n from first UI implementation | Pass | This feature's core purpose — directly implements the principle |
| XIV | Accessible light/dark UI | Pass | This feature's core purpose — directly implements the principle |
| XV | Docker-first self-hosting | Pass | No new infra; runs in existing `apps/web`/`apps/api` containers |
| XVI | Quality gates precede completion | Pass | First frontend test suite (Vitest) introduced as part of this feature's own quality gate, not deferred |
| XVII | Backward-compatible public contracts | Pass | New endpoint is additive; no existing contract changed |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL is the source of truth for preferences; browser storage (if any, e.g. an optimistic local cache) is never authoritative |
| XIX | Storage is S3-compatible by contract | N/A | No file storage in this feature |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute the required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/005-i18n-theme-design-system/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/web/src/
├── i18n/
│   ├── messages.ts        # consolidated catalog (merges 001's shell keys + 002's auth keys)
│   ├── useLocale.ts        # extended: reads/writes persisted preference, not just browser detect
│   └── LocaleProvider.tsx  # new: React context so useLocale's state isn't re-instantiated per component
├── theme/
│   ├── useTheme.ts          # extended: reads/writes persisted preference, live "system" tracking
│   ├── ThemeProvider.tsx    # new: React context
│   └── tokens.css            # new: design tokens as CSS custom properties, light+dark value sets
├── shell/                     # new
│   ├── AppShell.tsx            # sidebar + topbar layout, renders PRD §5 nav items
│   ├── Sidebar.tsx
│   ├── Topbar.tsx
│   └── routes.tsx               # new: react-router route definitions
├── ui/                          # new — reusable primitives
│   └── Button.tsx                 # reference primitive built from tokens.css (FR-009)
├── preferences/                   # new
│   ├── api/preferencesClient.ts     # calls the new backend endpoint
│   └── usePreferences.ts             # combines locale+theme persistence
├── auth/
│   └── i18n/messages.ts    # REMOVED — merged into top-level i18n/messages.ts (FR-013 consolidation)
└── main.tsx                  # updated to wrap App in LocaleProvider/ThemeProvider/Router

apps/web/tests/           # new — first frontend test directory
├── i18n/
├── theme/
└── shell/

apps/api/src/agenith/identity/
├── domain/entities.py         # + UserPreference dataclass
├── infrastructure/models.py    # + UserPreference ORM model
├── infrastructure/repository.py # + UserPreference CRUD
├── application/                  # + get_preferences.py, update_preferences.py
└── api/router.py                   # + GET/PUT /users/me/preferences

apps/api/migrations/versions/
└── <rev>_user_preferences.py
```

**Structure Decision**: Preferences live in `identity` (account-scoped data, same module that owns
`User`), not a new module — matches Constitution VI. Web gets 3 new top-level directories
(`shell/`, `ui/`, `preferences/`) alongside the extended `i18n/`/`theme/`; `auth/i18n/` is removed
as part of consolidation (FR-013), not left as dead code.

## Testing Strategy

Per Constitution XVI, first frontend test suite in the repo. Minimum required scenarios:

1. **Locale switch updates all visible text** (SC-001) — render the shell, switch locale, assert
   every text node changed language.
2. **Preference persistence round-trip** (SC-002) — set a preference, reload/re-mount, assert it's
   still applied (mocked API for unit test; one integration test against the real endpoint).
3. **Missing translation key falls back to default locale** (FR-005) — a deliberately incomplete
   locale entry resolves to the default locale's value, not a raw key/blank.
4. **User-generated content is never translated** (FR-004) — a Project name containing text that
   happens to match a translation key is rendered verbatim.
5. **"System" theme follows live OS changes; explicit selection does not** (FR-007) — simulate a
   `prefers-color-scheme` media query change and assert behavior differs based on the stored
   preference mode.
6. **Keyboard navigation reaches every shell nav item with visible focus** (FR-012, SC-004) —
   accessibility-focused test using Testing Library's accessibility queries.
7. **No hardcoded string lint/scan** (SC-003) — a representative static check (e.g., a test that
   scans shell component source for literal string JSX children not sourced from the catalog).

## Complexity Tracking

*No violations — table omitted.*
