# Agenith web design system

This file records the patterns that exist in the web application after feature 023. It extends
the paper/ink/amber system in `theme/tokens.css`; it is not a component roadmap. New UI should
reuse these selectors and tokens instead of introducing isolated colors, spacing, or controls.

## Foundations

- Colors: `--color-surface-*`, `--color-text-*`, `--color-border`, `--color-accent`, and the
  semantic `--color-success`, `--color-warning`, `--color-error` tokens in `theme/tokens.css`.
- Typography: `--font-family-base` for interface text and `--font-family-display` for headings,
  with `--font-size-*`, `--font-weight-*`, and `--line-height-*` tokens.
- Spacing and shape: `--space-1` through `--space-8`, `--radius-sm/md/lg`, and
  `--shadow-sm/md/lg`. Light, dark, and system themes redefine tokens rather than selectors.

## Application layout

- Authenticated frame: `.app-shell`, `.app-shell-body`, and `.app-shell-content` in
  `shell/shell.css`. Content is capped at `72rem`; `min-width: 0` prevents children from forcing
  horizontal page overflow.
- Sidebar: `.shell-sidebar`, `.shell-nav-link`, `[aria-current='page']`,
  `.shell-nav-link-unavailable`, and `.shell-nav-badge`. At `max-width: 767px` it becomes a
  wrapped horizontal list above the content; items remain reachable.
- Header: `.shell-topbar`, `.shell-topbar-title`, and `.shell-topbar-controls`. Signed-in identity
  uses `.shell-user-identity` plus `.shell-user-avatar-fallback`; long names truncate.
- Project context chip: `.shell-topbar-context` and `.shell-topbar-context-active`. This is the
  current-project indicator (the app has no separate breadcrumb trail). At the narrow breakpoint
  it occupies its own row.
- Feature heading: `.app-shell-content > section > h1`, including the amber accent rule.

## Content containers and collections

- Card: `.ds-card`. Existing Settings cards use the equivalent scoped selectors
  `.account-settings > section` and `.project-workspace-settings > section`.
- Stacked row list: the shared `.members-list ul`, `.boards-list ul`, `.tasks-list ul`,
  `.files-list ul`, and `.ideas-list ul` rules, with their matching `li` rules.
- Board lanes/cards: `.board-columns`, `.board-column`, and `.board-column li`. Lanes scroll
  horizontally at the narrow breakpoint instead of compressing below their usable width.
- Table: wrap a semantic `<table class="ds-table">` in `.ds-table-wrap`. The wrapper owns
  narrow-width horizontal scrolling; headings and cell borders are provided by `.ds-table`.

## Forms and actions

- Forms inside `.app-shell-content` share vertical rhythm and label/control sizing through the
  `form`, `form label`, and `input/select/textarea` rules in `shell.css`.
- Buttons use the global `button` rules in `styles.css`; auth primary/secondary variants are
  scoped under `.auth-shell`. Tabs use `.settings-tabs` with `role="tab"` and
  `[aria-selected='true']`.
- All interactive controls inherit the global `:focus-visible` ring from `theme/tokens.css`.

## Dialogs

Render a fixed `.ds-dialog-backdrop` around a semantic dialog (`role="dialog"`,
`aria-modal="true"`) with `.ds-dialog`; place action buttons in `.ds-dialog-actions`. The panel
is viewport-capped and scrolls internally. Focus trapping/restoration and Escape handling remain
the responsibility of the React dialog component using this CSS pattern.

## Feedback states

- Loading: `.state-loading` with `role="status"`; it includes a token-colored progress spinner
  and respects `prefers-reduced-motion`.
- Empty/no-context: `.state-empty`; neutral dashed treatment, used when a valid request has no
  data or no project context.
- Success/informational update: `[role='status']`; surface panel with a success-colored edge.
- Error/RBAC denial: `[role='alert']`; error-colored edge and text. Settings maps authorization
  failures to `settingsForbidden`, so denial is visually distinct from unavailable capability.
- Not built yet: `.state-empty.state-unavailable` and the sidebar's
  `.shell-nav-link-unavailable`/`.shell-nav-badge`; neutral and muted, never error-colored.

## Pre-auth layout

The login/register experience uses `.shell`, `.hero`, `.auth-shell`, and `.api-status` from
`styles.css`. It switches from split columns to stacked hero/form at `max-width: 900px`; form
labels, controls, primary submit, secondary actions, and status panels are all scoped there.
