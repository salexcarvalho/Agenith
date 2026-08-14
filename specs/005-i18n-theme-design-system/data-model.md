# Data Model: i18n, Theme & Design System

## UserPreference (new, in `identity` module — research.md Decision 4)

| Field | Type | Notes |
|---|---|---|
| `id` | UUID, PK | |
| `user_id` | UUID, FK → User, not null, unique | 1:1 with User |
| `locale` | enum(`en-US`, `pt-BR`), not null, default `en-US` | FR-003 |
| `theme` | enum(`light`, `dark`, `system`), not null, default `system` | FR-006, FR-008 |
| `created_at` | timestamptz, not null | |
| `updated_at` | timestamptz, not null | |

**Uniqueness**: `user_id` unique — at most one preference row per User; created lazily on first
write (a user who never sets a preference has no row, and reads fall back to the FR-003/FR-006
defaults — browser-detected locale, system theme).

**No audit trail** (research.md Decision 6) — plain `updated_at` is sufficient.

## Translation Catalog (not a DB entity — static, build-time)

`apps/web/src/i18n/messages.ts` — a single merged object keyed by locale, each locale mapping
translation keys to strings. Consolidates 001's shell keys (`title`, `subtitle`, `apiOk`, etc.) and
002's `auth/i18n/messages.ts` keys (`loginTitle`, `registerSubmit`, etc.) into one namespace, plus
new keys for the shell/navigation/token-consuming primitive introduced by this feature.

**Structure** (illustrative — exact key set finalized during implementation):

```ts
export const messages = {
  'en-US': { /* shell.*, auth.*, nav.* keys */ },
  'pt-BR': { /* same keys, same shape */ },
} as const;
```

**Fallback rule** (FR-005): a lookup helper resolves `messages[locale][key] ?? messages[DEFAULT_LOCALE][key]`
— never returns `undefined`/raw key to a component.

## Design Tokens (not a DB entity — CSS custom properties, research.md Decision 2)

`apps/web/src/theme/tokens.css` — semantic tokens defined on `:root` (light values) and redefined
under `:root[data-theme="dark"]`.

**Illustrative token categories** (exact names finalized during implementation):

| Category | Example tokens |
|---|---|
| Color | `--color-surface-primary`, `--color-surface-secondary`, `--color-text-primary`, `--color-text-secondary`, `--color-border`, `--color-focus-ring`, `--color-accent` |
| Spacing | `--space-1` through `--space-8` (scale, not literal px per component) |
| Typography | `--font-size-body`, `--font-size-heading`, `--font-weight-regular`, `--font-weight-bold` |

Both light and dark value sets MUST meet WCAG 2.1 AA contrast (spec Assumptions) for
foreground/background pairings used in shell surfaces and the reference primitive.

## Navigation Item (not a DB entity — static config array)

`apps/web/src/shell/routes.tsx` defines the PRD §5 navigation list as a static array (not
server-driven in this feature's scope — no admin-configurable navigation), each entry with a route
path, translation key (label), icon reference, and an `available: boolean` flag (FR-011 — items for
unimplemented features render but flagged unavailable).

```ts
type NavItem = {
  path: string;
  labelKey: string;   // translation key, not literal string (FR-001)
  available: boolean; // false for Boards/Tasks/etc. until those features ship
};
```
