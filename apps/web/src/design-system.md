# Agenith web design system

This file records the patterns that exist in the web application after features 023 and the
visual redesign (phase 5). It extends the ink/blue system in `theme/tokens.css`. Most UI is still
CSS-class convention (see Foundations/Content containers below) — reuse these selectors and
tokens instead of introducing isolated colors, spacing, or controls. A small set of real React
components now exists in `ui/` (see Components) where behavior, not just styling, needed
centralizing (dialogs) or where the same JSX shape repeats across many screens (page headers,
card headers, badges, empty states) — this is a deliberate, minimal set, not a component
roadmap either.

## Foundations

- Colors: `--color-surface-*`, `--color-text-*`, `--color-border`, `--color-accent`, and the
  semantic `--color-success`, `--color-warning`, `--color-error` tokens in `theme/tokens.css`.
- Typography: `--font-family-base` for interface text and `--font-family-display` for headings,
  with `--font-size-*`, `--font-weight-*`, and `--line-height-*` tokens.
- Spacing and shape: `--space-1` through `--space-8`, `--radius-sm/md/lg`, and
  `--shadow-sm/md/lg`. Light, dark, and system themes redefine tokens rather than selectors.

## Application layout

- Authenticated frame: `.app-shell`, `.app-shell-body`, and `.app-shell-content` in
  `shell/shell.css`. Content flows up to `--content-max-width` (90rem); `min-width: 0` prevents
  children from forcing horizontal page overflow. Single-column screens (Settings, dialogs,
  forms) opt into the narrower `.content-narrow` (44rem) utility instead of relying on a
  blanket cap, so dense screens (boards, tables, the brainstorm canvas) use the full width.
- Sidebar: `.shell-sidebar`, `.shell-nav-link`, `[aria-current='page']`,
  `.shell-nav-link-unavailable`, and `.shell-nav-badge`, grouped into sections via
  `.shell-nav-section-label`. Width is `--sidebar-width-expanded`/`--sidebar-width-collapsed`,
  toggled by the user (persisted, `useSidebarCollapse`) — not viewport-driven. At
  `max-width: 767px` it becomes a wrapped horizontal list above the content; items remain
  reachable.
- Header: `.shell-topbar`, `.shell-topbar-title`, and `.shell-topbar-controls`. Signed-in identity
  uses `.shell-user-identity` plus `.shell-user-avatar-fallback`; long names truncate.
- Project context chip: `.shell-topbar-context` and `.shell-topbar-context-active`. This is the
  current-project indicator (the app has no separate breadcrumb trail). At the narrow breakpoint
  it occupies its own row.
- Feature heading: `.app-shell-content > section > h1`, including the amber accent rule.

## Components (`apps/web/src/ui/`)

- `PageHeader` — title + optional description/icon/actions, renders `.page-header`. Replaces the
  bare `<h1>` most top-level screens used to open with; the icon is what makes otherwise
  identical screens (e.g. AI administration vs. SpecKit vs. Notifications vs. Approvals) read as
  distinct.
- `Card` — thin wrapper over `.ds-card` with an optional title/icon/actions header
  (`.ds-card-header`). Use plain `.ds-card` directly when no header is needed.
- `Badge` — `variant: neutral | info | success | warning | error`, renders `.ds-badge`. Semantic
  variants are outlined, not filled — the label text always carries the meaning, never color
  alone.
- `Dialog` — centralizes focus trap, initial focus, Escape-to-close, backdrop-click-to-close, and
  focus restoration around the `.ds-dialog*` CSS pattern below. Use this instead of hand-rolling
  a dialog's interaction behavior per feature.
- `EmptyState` — icon + message + optional action, renders `.state-empty.ds-empty-state`.
- `Button` (pre-existing) — `variant: primary | secondary | tertiary`.
- Icons: `@phosphor-icons/react`, `weight="regular"`, used only at structural boundaries (nav
  items, page/card identity, empty states) — never in table rows, body copy, or form fields.
- `Table` stays CSS-only (`.ds-table`/`.ds-table-wrap` below) — cell content varies too much
  (links, buttons, inline forms) for a component wrapper to add value over the plain convention.

## Content containers and collections

- Card: `.ds-card`, or the `Card` component above when a header is needed. Existing Settings
  cards use the equivalent scoped selectors `.account-settings > section` and
  `.project-workspace-settings > section`.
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
is viewport-capped and scrolls internally. Use the `Dialog` component (`ui/Dialog.tsx`) for this
— it owns focus trapping/restoration and Escape/backdrop-click handling so features don't
reimplement it (or, as `OwnershipTransferDialog` did before the redesign, skip it).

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
