# Feature Specification: i18n, Theme & Design System

**Feature Branch**: `005-i18n-theme-design-system`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Establish bilingual UI, light/dark themes, design tokens and the
reusable application shell. Sources: Constitution XIII (i18n from first UI implementation), XIV
(Accessible light/dark UI), PRD §5 (Tenancy and navigation — Project navigation item list:
Overview, Brainstorm, Ideas, Boards, Tasks, AI/Assistance, Runs/Activity, Members, Integrations,
Files, Settings), specs/backlog/005-i18n-theme-design-system.md. In scope: pt-BR/en-US translation
infrastructure, no hardcoded user-facing copy in feature components, light/dark/system theme
preference, design tokens and reusable primitives, responsive sidebar/topbar/project navigation
shell, accessibility baseline and keyboard focus states. Out of scope: complete component library,
marketing website, custom user themes. Dependency 001-foundation-monorepo-infra is complete — the
Web app (Vite/React/TypeScript) exists with a placeholder-only i18n/theme scaffold
(`apps/web/src/i18n/messages.ts`, `useLocale.ts`, `useTheme.ts`) that this feature replaces/expands:
the current scaffold is a hardcoded 6-key message table with no persistence, no design tokens, and
no navigation shell — it was a minimal foundation placeholder, not a completed implementation of
this feature's scope."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - User switches interface language without losing context (Priority: P1)

A user changes the application's display language between pt-BR and en-US at any point while using
Agenith, and every user-facing string across the current view updates immediately, without a page
reload or loss of their current navigation state (open Project, active view).

**Why this priority**: i18n is the foundational requirement this feature exists to deliver
(Constitution XIII, mandatory baseline) — every other UI feature built afterward depends on the
translation infrastructure existing first, since retrofitting i18n into already-built components is
far more expensive than building on it from the start.

**Independent Test**: Can be fully tested by a user on any screen switching the language setting and
confirming 100% of visible text (not just a sample) re-renders in the selected language with no
navigation state lost.

**Acceptance Scenarios**:

1. **Given** a user viewing any screen in en-US, **When** they switch the language preference to
   pt-BR, **Then** all user-facing text on that screen updates to pt-BR immediately, and their
   current location (Organization/Workspace/Project/view) is unchanged.
2. **Given** a newly registered user with no explicit language preference set, **When** they first
   load the application, **Then** the system selects a reasonable default locale (browser-language
   detection with a defined fallback) rather than presenting an empty or broken UI.
3. **Given** a user with a saved language preference, **When** they return in a later session
   (same device or a different one), **Then** their preference is remembered and applied without
   them having to reselect it.
4. **Given** a screen containing dynamic or user-generated content (e.g., a Project name), **When**
   the language is switched, **Then** only the system's own UI chrome/labels are translated —
   user-generated content is never mistranslated or altered.

---

### User Story 2 - User switches between light, dark, and system theme (Priority: P1)

A user selects a light theme, a dark theme, or "follow system," and the entire application's visual
appearance updates accordingly, remaining legible and accessible in both modes.

**Why this priority**: Equal priority to i18n — Constitution XIV makes this a baseline requirement,
and like i18n, retrofitting theme-awareness into components built without design tokens is
expensive, so this must exist before other UI features are built on top of it.

**Independent Test**: Can be fully tested by a user switching between light, dark, and system theme
options and confirming every visible surface (background, text, borders, interactive states)
updates to use the correct palette with sufficient contrast in each mode.

**Acceptance Scenarios**:

1. **Given** a user with no theme preference set, **When** they load the application, **Then** the
   system defaults to following the operating system's light/dark preference.
2. **Given** a user viewing the application, **When** they explicitly select "Light" or "Dark,"
   **Then** the application immediately switches to and remains in that theme regardless of
   subsequent operating-system theme changes, until they change the preference again or select
   "System."
3. **Given** a user with a saved theme preference, **When** they return in a later session, **Then**
   their preference is remembered and applied without re-selection.
4. **Given** any interactive element (button, input, link) in either theme, **When** it receives
   keyboard focus, **Then** a visible focus indicator meeting baseline accessibility contrast is
   shown (Constitution XIV).

---

### User Story 3 - User navigates the application shell across Organization/Workspace/Project context (Priority: P2)

A user uses a persistent sidebar and topbar to see their current Organization/Workspace/Project
context, switch between the Project-level navigation items (Overview, Brainstorm, Ideas, Boards,
Tasks, AI/Assistance, Runs/Activity, Members, Integrations, Files, Settings per PRD §5), and access
the project switcher, on both desktop and tablet viewport sizes.

**Why this priority**: Second priority because it depends on i18n/theme (Stories 1-2) existing as
the foundation the shell's own chrome is built on, but is itself the reusable structural piece every
later content feature (006+) renders inside, so it must exist before those features can be built.

**Independent Test**: Can be fully tested by a user with access to a Project loading the
application, confirming the sidebar/topbar render the correct tenancy context and all PRD §5
navigation items are present and reachable, at both a desktop and a tablet viewport width.

**Acceptance Scenarios**:

1. **Given** a user with access to at least one Project, **When** they load the application,
   **Then** the shell displays their current Organization/Workspace/Project context and a
   navigation surface listing the PRD §5 Project navigation items.
2. **Given** the application shell at a desktop viewport width, **When** compared to the same shell
   at a tablet viewport width, **Then** the layout adapts (e.g., collapsible sidebar) while all
   navigation items remain reachable, none silently hidden without an alternate access path.
3. **Given** a user navigating via keyboard only (no mouse), **When** they tab through the shell,
   **Then** every interactive navigation element is reachable and its focus state is visible
   (Constitution XIV).
4. **Given** the shell's navigation items for features not yet implemented in the roadmap (e.g.,
   Boards, Tasks — later features), **When** the user views them, **Then** they are visibly present
   per PRD §5's list but MAY be presented as not-yet-available rather than broken or missing links.

---

### User Story 4 - Design tokens ensure visual consistency across new components (Priority: P2)

A developer building a later feature's UI (006+) uses a shared set of design tokens (colors,
spacing, typography) and reusable primitives (button, input, card, etc.) instead of hardcoding
values, so new screens automatically stay visually consistent and theme/locale-aware.

**Why this priority**: This is the enabling infrastructure for every subsequent frontend feature,
but its value is only realized once a second feature actually consumes it — it ships alongside the
shell (Story 3) as the mechanism that makes the shell (and everything built after it) consistent,
rather than being independently user-facing.

**Independent Test**: Can be fully tested by building one sample reusable primitive (e.g., a button)
using only the token set, confirming it correctly reflects both themes and requires no
component-specific hardcoded color/spacing values.

**Acceptance Scenarios**:

1. **Given** the design token set, **When** a developer inspects it, **Then** it defines color,
   spacing, and typography values abstractly (e.g., semantic names like "surface-primary," not
   literal hex codes) so the same token resolves differently per active theme.
2. **Given** a reusable primitive built from tokens, **When** the theme changes, **Then** the
   primitive updates its appearance without any component-level code change.
3. **Given** the token set, **When** used by a component requiring a color/spacing value not yet
   defined, **Then** the gap is visible (e.g., a clearly missing token) rather than silently
   falling back to a hardcoded value that would drift from the system.

---

### Edge Cases

- What happens when a translation key is requested that has no translation for the active locale?
  The system MUST fall back to the default locale's value for that key rather than showing a raw
  key name or blank text, and this MUST be treated as a build-time or development-time signal to
  add the missing translation, not a silent permanent gap.
- What happens when the operating system's theme preference changes while the user has explicitly
  selected "System"? The application MUST follow the OS change live, without requiring a reload.
  (This does not apply when the user has explicitly selected "Light" or "Dark" — see US2 scenario
  2.)
- What happens when a user's saved language or theme preference exists on the server (multi-device)
  but their current device also has a local/browser-level default? The saved preference (once
  loaded) takes precedence over browser/OS defaults; the browser/OS default is only used before any
  saved preference is known (first-ever load, US1 scenario 2 / US2 scenario 1).
- What happens on a viewport narrower than the tablet breakpoint (mobile web browser, distinct from
  the native mobile app which is a later feature)? This feature's responsive baseline explicitly
  targets desktop and tablet only, per the backlog brief's acceptance baseline — mobile-web-specific
  layout is not required to be optimized in this feature (native mobile app navigation is a separate
  later feature's scope).
- What happens to the existing placeholder scaffold (`apps/web/src/i18n/`, `apps/web/src/theme/`)
  built in 001? It is replaced by this feature's real implementation, not preserved alongside it —
  no dual i18n/theme system should exist after this feature ships.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST provide a translation infrastructure supporting at minimum `en-US`
  and `pt-BR`, with every user-facing string in shell/foundation components sourced from it — no
  user-facing string MUST be hardcoded outside the translation layer (Constitution XIII).
- **FR-002**: The system MUST allow a user to switch the active display language at any time, with
  the change reflected immediately across all currently visible user-facing text, without a page
  reload or navigation state loss.
- **FR-003**: For an authenticated user, the system MUST persist their language preference across
  sessions and devices, applying browser-language detection with a defined default fallback only
  when no saved preference exists yet. For an unauthenticated visitor (e.g., on the login/register
  screens), no server-side persistence is available — the system MUST still apply browser-language
  detection with the same default fallback, scoped to that browser session only; this
  unauthenticated behavior is not a lesser feature, it is the correct behavior for a visitor the
  system does not yet have an account to persist against.
- **FR-004**: The system MUST NOT translate or alter user-generated content (e.g., Project/Workspace
  names) when the display language changes — only the system's own UI chrome and labels are
  translated.
- **FR-005**: The system MUST fall back to the default locale's translation when a non-default
  locale is missing a translation key, never displaying a raw key or blank text to the user. A
  translation key missing from the default locale itself is a content defect, not a runtime case
  this feature's fallback needs to handle further — SC-003's hardcoded-string scan (which also
  catches catalog completeness for the default locale) is the mechanism that prevents this case
  from occurring, not a second runtime fallback layer.
- **FR-006**: The system MUST support light, dark, and "follow system" theme preferences, defaulting
  to "follow system" when no preference has been explicitly set — this default applies equally to
  authenticated and unauthenticated visitors.
- **FR-007**: When a user explicitly selects light or dark theme, the system MUST remain in that
  theme regardless of subsequent OS-level theme changes, until the user changes the preference
  again. When set to "follow system," OS theme changes MUST be reflected live without a reload.
- **FR-008**: For an authenticated user, the system MUST persist their theme preference across
  sessions and devices, the same way language preference is persisted (FR-003). For an
  unauthenticated visitor, theme preference (including an explicit light/dark override, not just
  the "system" default) is scoped to that browser session only, consistent with FR-003's
  unauthenticated-locale handling — the moment the visitor authenticates, their session-scoped
  choice SHOULD carry forward as the initial value written to their new persisted preference rather
  than being discarded.
- **FR-009**: The system MUST provide a design token set (color, spacing, typography) using
  semantic naming, such that the same token resolves to different concrete values per active theme,
  and MUST provide at least one reusable primitive component built entirely from these tokens as a
  proof of the pattern.
- **FR-010**: The system MUST provide a responsive application shell (sidebar + topbar) displaying
  the user's current Organization/Workspace/Project context and the PRD §5 Project navigation item
  list (Overview, Brainstorm, Ideas, Boards, Tasks, AI/Assistance, Runs/Activity, Members,
  Integrations, Files, Settings), functional at both desktop and tablet viewport widths.
- **FR-011**: Navigation items corresponding to features not yet implemented in the product roadmap
  MUST still be visibly present in the shell (per PRD §5's complete list) but MUST clearly indicate
  they are not yet available, rather than behaving as broken links or being silently omitted.
- **FR-012**: Every interactive element in the shell and in reusable primitives MUST be reachable via
  keyboard navigation in a logical order matching visual reading order, and MUST show a visible
  focus indicator meeting WCAG 2.1 AA contrast (3:1 minimum against adjacent colors for the focus
  indicator itself), in both light and dark themes (Constitution XIV).
- **FR-013**: The system MUST replace the placeholder i18n/theme scaffold created in
  001-foundation-monorepo-infra with this feature's real implementation — no parallel/duplicate
  i18n or theme mechanism MUST remain after this feature ships.

### Key Entities

- **UserPreference** (extends the User identity from 002, or a related settings record): Stores a
  User's persisted `locale` (`en-US` | `pt-BR`) and `theme` (`light` | `dark` | `system`)
  preferences, associated 1:1 with the User.
- **Design Token**: A semantic, theme-aware value (color/spacing/typography) referenced by name
  rather than literal value; not a database entity — a build-time/runtime front-end concept.
- **Translation Catalog**: The structured set of translation keys → localized strings for each
  supported locale (`en-US`, `pt-BR`); not a database entity in this feature's scope (static
  catalog, not admin-editable content).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A user can switch the display language and see 100% of the current screen's system
  UI text (excluding user-generated content) reflect the new language within the same interaction,
  with zero page reloads.
- **SC-002**: A user's language and theme preferences, once set, persist across 100% of subsequent
  sessions and devices where they are authenticated, until explicitly changed again.
- **SC-003**: Zero user-facing strings in shell/foundation components are hardcoded outside the
  translation layer, verified by a representative scan/lint of shell component source.
- **SC-004**: The application shell renders all PRD §5 navigation items and remains fully keyboard-
  navigable at both desktop and tablet viewport widths, verified by a representative accessibility
  test pass.
- **SC-005**: Both light and dark themes meet baseline accessibility contrast on all shell surfaces
  and the one reference primitive component, verified by a representative contrast check.

## Assumptions

- "Baseline accessibility contrast" means WCAG 2.1 AA contrast ratios (4.5:1 normal text, 3:1 large
  text/UI components) — this is the industry-standard baseline implied by Constitution XIV's
  "accessible light/dark UI" without the Constitution naming a specific standard, and is a
  reasonable default rather than a product decision requiring human input.
- "Tablet" breakpoint follows standard responsive web conventions (approximately 768px+) absent a
  project-specific design system already defining one — no existing design system doc names a
  different breakpoint.
- Full mobile-web optimization (phone-width browser) is out of scope per the backlog brief's
  "desktop/tablet" acceptance baseline; the native mobile app (later feature, React Native + Expo)
  is the intended phone-form-factor experience, not a responsive web layout.
- "Reusable primitives" in this feature's scope means establishing the pattern (token consumption)
  with at least one built example, not delivering a complete component library — explicitly a
  non-goal per the backlog brief.
- Shared tokens being "reusable by web and mobile where appropriate" (backlog brief) means the
  token *values/semantics* (e.g., a color palette definition) are structured so a later mobile
  feature can reference the same source of truth — it does not require this feature to build the
  React Native theme consumption layer itself, which belongs to the mobile foundation feature.
