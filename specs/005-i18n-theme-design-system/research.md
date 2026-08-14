# Research: i18n, Theme & Design System

## Decision 1: Extend the hand-rolled i18n pattern, don't adopt react-intl/i18next

**Decision**: Consolidate 001's `messages.ts`/`useLocale.ts` pattern and 002's duplicate
`auth/i18n/messages.ts` into one catalog, keep the same plain-object-lookup mechanism (no ICU
message format, no pluralization library), just add persistence and context-based state sharing.

**Rationale**: The existing pattern already works for the two locales required (FR-001); nothing in
the spec requires ICU plural rules, rich formatting, or lazy-loaded locale bundles at this feature's
scale. Introducing `react-intl`/`i18next` now would add a dependency and a new API surface for a
problem the current approach already solves. If a later feature needs pluralization/interpolation
beyond simple key lookup, that's an incremental addition to the same catalog shape, not a rewrite.

**Alternatives considered**: `react-intl` — rejected as premature; `i18next` — same; both add
bundle size and a learning-curve surface not justified by 2 static locales and no plural/ICU
requirement yet.

## Decision 2: CSS custom properties for design tokens, no CSS-in-JS or Tailwind

**Decision**: `apps/web/src/theme/tokens.css` defines semantic tokens as CSS custom properties
(`--color-surface-primary`, `--space-2`, etc.), redefined under `[data-theme="dark"]`. `useTheme`
sets `document.documentElement.dataset.theme` (already the pattern in 001's placeholder — kept, not
replaced).

**Rationale**: Zero runtime cost (no CSS-in-JS style recalculation), zero new dependency, and
matches the existing `useTheme.ts` mechanism from 001 almost exactly (it already sets
`documentElement.dataset.theme`) — this feature only needs to attach real token values to that
existing attribute-based hook, not replace the hook's mechanism. Native browser support for CSS
custom properties needs no build step or PostCSS plugin.

**Alternatives considered**: Tailwind CSS — rejected as a much larger adoption decision (utility-
class methodology across the whole app) than this feature's scope of "design tokens + one reference
primitive" warrants; styled-components/Emotion (CSS-in-JS) — rejected for added runtime cost and
bundle size with no requirement here that demands dynamic per-component style computation.

## Decision 3: Introduce `react-router` now, as a prerequisite for the shell

**Decision**: Add `react-router` (the only new JS dependency this feature requires beyond what
CSS-token/i18n decisions already ruled out) so the shell's PRD §5 navigation items are real routes.

**Rationale**: The current `apps/web` has zero routing (`main.tsx` renders one `App` component with
no URL-based navigation). A sidebar listing 11 navigation items (PRD §5) that don't correspond to
actual routes would not satisfy FR-010's "reachable" requirement meaningfully — clicking "Boards"
needs to go somewhere addressable, even if that destination is a "not yet available" placeholder
screen (FR-011) for features not yet built. `react-router` is the de facto standard for this in the
React ecosystem, avoiding a custom router implementation.

**Alternatives considered**: Hand-rolled routing (a simple `useState`-based view switcher) —
rejected because it wouldn't produce real, bookmarkable/shareable URLs, which later features (deep
links to a specific Project view) will need; building that later would mean redoing this feature's
shell work.

## Decision 4: `UserPreference` lives in `identity`, not a new module

**Decision**: `UserPreference` (locale, theme) is added to the existing `identity` module
(`apps/api/src/agenith/identity/`), not a new `preferences` or `settings` module.

**Rationale**: It's 1:1 account-scoped data belonging conceptually to the User, exactly like
`Session` or `EmailVerificationToken` already do in `identity`. Creating a new module for a single
2-column table would violate Constitution VI's "well-bounded modular monolith" — a new boundary
needs a concrete reason, and "this data is also about the user" isn't one.

**Alternatives considered**: A new `settings` module anticipating future account-settings growth —
rejected as premature; `identity` can absorb more account-scoped concerns until there's a concrete
reason (size, ownership, security boundary) to split it out, per Constitution VI's extraction
criteria.

## Decision 5: First frontend test suite uses Vitest + React Testing Library

**Decision**: Introduce `vitest` + `@testing-library/react` as `apps/web`'s first test tooling.

**Rationale**: Vitest is Vite-native (zero extra config for a Vite-based project, unlike Jest which
needs a separate transform pipeline), and React Testing Library is the standard for
accessibility-oriented component testing — directly relevant to this feature's keyboard-navigation/
focus-state requirements (FR-012).

**Alternatives considered**: Jest — rejected, requires additional Vite-interop configuration Vitest
doesn't need; Playwright/Cypress (E2E) — not rejected outright but out of this feature's scope,
component-level testing is sufficient for FR-001–FR-013's requirements; an E2E suite is a
cross-cutting concern for a later hardening feature (022), not this one.

## Decision 6: No audit trail for preference changes

**Decision**: `UserPreference` updates are not written to `AuthorizationAuditEvent` (004) or any
audit table.

**Rationale**: Constitution XII scopes auditability to "sensitive mutations, approval decisions, AI
runs and external integration actions." A user changing their own display language or theme is none
of those — it's a personal UI preference with no security, approval, or cross-user implication.
Matches 003's research.md precedent of scoping audit tables to genuinely sensitive domains rather
than blanket-applying audit to all mutations.

**Alternatives considered**: Logging preference changes to `AuthorizationAuditEvent` for
completeness — rejected as scope creep against Constitution XII's actual language and 003/004's
established precedent of a deliberately scoped audit domain, not a catch-all.
