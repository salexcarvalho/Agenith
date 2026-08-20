---
name: Agenith
description: Self-hosted project workspace where AI proposes and a human decides.
colors:
  signal-blue: "#1868db"
  signal-blue-dark: "#5b9df0"
  signal-blue-ink: "#1553ae"
  signal-blue-ink-dark: "#5b9df0"
  signal-blue-hover: "#1458ba"
  signal-blue-hover-dark: "#6ba7f2"
  signal-blue-active: "#114b9e"
  signal-blue-active-dark: "#7cb1f3"
  signal-blue-wash: "#d7e6fb"
  signal-blue-wash-dark: "#16264a"
  ink: "#101214"
  ink-secondary: "#292a2e"
  ink-tertiary: "#5d6470"
  ink-inverted: "#ffffff"
  surface: "#ffffff"
  surface-raised: "#e9f2fe"
  surface-sunken: "#d7e6fb"
  hairline: "#cddcf3"
  hairline-strong: "#6580a8"
  surface-dark: "#101214"
  surface-raised-dark: "#17191c"
  surface-sunken-dark: "#1f2226"
  hairline-dark: "#262b31"
  hairline-strong-dark: "#616d7c"
  ink-dark: "#f3f6fb"
  ink-secondary-dark: "#c7d2e0"
  ink-tertiary-dark: "#8b95a6"
  success: "#157f4a"
  warning: "#96571c"
  error: "#c0311f"
  success-dark: "#3fbf7f"
  warning-dark: "#e2984f"
  error-dark: "#ef6461"
typography:
  display:
    fontFamily: "Outfit, Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "1.5rem"
    fontWeight: 500
    lineHeight: 1.2
    letterSpacing: "normal"
  headline:
    fontFamily: "Outfit, Inter, sans-serif"
    fontSize: "1.25rem"
    fontWeight: 500
    lineHeight: 1.2
  title:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.9375rem"
    fontWeight: 500
    lineHeight: 1.2
  body:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif"
    fontSize: "0.6875rem"
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: "0.06em"
rounded:
  sm: "4px"
  md: "6px"
  lg: "8px"
  xl: "10px"
  pill: "9999px"
spacing:
  1: "4px"
  2: "8px"
  3: "12px"
  4: "16px"
  5: "20px"
  6: "24px"
  7: "32px"
  8: "40px"
components:
  button-primary:
    backgroundColor: "{colors.signal-blue}"
    textColor: "{colors.ink-inverted}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
    typography: "{typography.label}"
  button-primary-hover:
    backgroundColor: "{colors.signal-blue-hover}"
    textColor: "{colors.ink-inverted}"
  button-disabled:
    backgroundColor: "{colors.surface-sunken}"
    textColor: "{colors.ink-tertiary}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  button-secondary:
    backgroundColor: "{colors.surface-raised}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  button-tertiary:
    backgroundColor: "transparent"
    textColor: "{colors.signal-blue}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  button-danger:
    backgroundColor: "transparent"
    textColor: "{colors.error}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  card:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.md}"
    padding: "8px"
  input:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  badge-neutral:
    backgroundColor: "{colors.surface-sunken}"
    textColor: "{colors.ink-secondary}"
    rounded: "{rounded.pill}"
    padding: "1px 8px"
  badge-info:
    backgroundColor: "{colors.signal-blue-wash}"
    textColor: "{colors.signal-blue-ink}"
    rounded: "{rounded.pill}"
    padding: "1px 8px"
  nav-item:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
    padding: "4px 8px"
  nav-item-active:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.sm}"
  dialog:
    backgroundColor: "{colors.surface}"
    textColor: "{colors.ink}"
    rounded: "{rounded.lg}"
    padding: "12px"
    width: "min(30rem, 100%)"
---

# Design System: Agenith

## 1. Overview

**Creative North Star: "The Control Room"**

Agenith looks like a well-lit control room, not a dashboard product. Every state that matters —
what is pending your approval, what an AI proposed, what a run did — is legible at rest, without
hovering, expanding or guessing. Nothing moves on its own; nothing changes color to celebrate
itself. The operator glances at the surface and knows the state of the system. That is the whole
job of the visual layer.

The system is built from one accent, one type family for UI (a display face reserved for headings),
three flat surfaces and a hairline border. Depth is tonal, not shadowed. Density is deliberate: the
base unit is 4px and body text sits at 13px, because these users hold many projects at once and
hiding information from them is not kindness. Legibility at that density is bought with hierarchy,
alignment and restraint — never with more boxes, more borders, or more color.

It explicitly rejects the heavyweight enterprise tracker: chaotic density, deep nested menus,
corporate gray with no hierarchy, every screen equally loud. It equally rejects the generic SaaS
surface — hero-metric templates, identical card grids, gradient text, purple-blue gradients — and
the chatbot-first AI aesthetic where sparkles imply autonomy. In Agenith, AI output is a proposal
rendered at proposal weight, sitting next to an approval control.

**Key Characteristics:**
- One accent (Signal Blue) carrying primary action, current selection and active state only.
- Flat surfaces separated by 1px hairlines and tonal shifts; shadows reserved for true overlays.
- 4px spacing grid; compact 13px body; fixed rem type scale (never fluid/clamped).
- Semantic status vocabulary that always pairs color with a word — never color alone.
- Mandatory light and dark themes, system-following with explicit override.
- Motion is state feedback at 100–200ms, honoring `prefers-reduced-motion` everywhere.
- A named stacking scale; no raw `z-index` for anything that layers above the page.

## 2. Colors

A near-black ink over cool blue-tinted surfaces, with a single confident blue doing all the
signaling and a semantic set (green/amber/red) that stays decoupled from the brand.

### Primary
- **Signal Blue** (`#1868db` light / `#5b9df0` dark): the only accent. Primary buttons, the active
  navigation item's marker and icon, focus rings, links, tertiary-button text, informational badges.
  It never appears as decoration, never as a background wash on a whole section, never in a gradient.
- **Signal Blue Ink** (`#1553ae` light / `#5b9df0` dark): the accent when it is *text*, not fill.
  The fill value is calibrated behind white labels (5.20:1) and drops to 4.11:1 as ink on the
  wash; this is the same blue two steps darker — 7.29:1 on the content surface, 5.76:1 on the
  wash. Informational badges, the selected item in a switcher, tertiary-button labels.
  In dark the accent already clears its own wash, so the two values coincide.
- **Signal Blue Wash** (`#d7e6fb` light / `#16264a` dark): the low-energy companion of the accent.
  Backs informational badges and the hover state of tertiary buttons. Not a surface color.
- **Pressed and hover fills** (`#1458ba` / `#114b9e` light, `#6ba7f2` / `#7cb1f3` dark): light
  darkens the accent under the cursor, dark **lightens** it. Mixing toward black in dark mode
  dropped the button's own label to 3.75:1.

### Secondary
There is no secondary brand color, by design. Semantic status colors below are not brand colors and
must not be borrowed for emphasis.

### Neutral
- **Ink** (`#101214` light / `#f3f6fb` dark): primary text, and the pre-auth hero's background.
- **Ink Secondary** (`#292a2e` light / `#c7d2e0` dark): body prose, form labels, table headers.
- **Ink Tertiary** (`#5d6470` light / `#8b95a6` dark): metadata, unavailable items, empty-state
  icons, disabled-control labels. Never body copy. The light value was `#6b7280` until it was
  measured against the tinted sidebar rather than pure white — 4.83:1 became 4.28:1 there.
- **Surface** (`#ffffff` light / `#101214` dark): content plane. Cards, tables, dialogs, the active
  nav item lifting out of the sidebar.
- **Surface Raised** (`#e9f2fe` light / `#17191c` dark): the second neutral layer — sidebar, table
  headers, secondary buttons. The sidebar being tinted is what makes the content plane read as content.
- **Surface Sunken** (`#d7e6fb` light / `#1f2226` dark): hover fills, neutral badges.
- **Hairline** (`#cddcf3` light / `#262b31` dark): grouping borders — cards, tables, dividers,
  panels. 1px. Always. At ~1.4:1 it is a *visual* separator and nothing more.
- **Hairline Strong** (`#6580a8` light / `#616d7c` dark): the border of an interactive control
  whose fill matches the page — text fields, selects, the project switcher, the collapse
  toggle, the locale select, the theme group. Those borders are the only thing saying "a control lives here", which makes them
  component boundaries under WCAG 1.4.11 and puts them at ≥3:1 (4.03 / 3.56 against surface).

### Semantic
- **Success** (`#157f4a` / `#3fbf7f`), **Warning** (`#96571c` / `#e2984f`), **Error** (`#c0311f` /
  `#ef6461`). Warning is deliberately amber and decoupled from the accent so it keeps signaling in
  the one place the product cares most: when the system is waiting on a human decision.

### Named Rules
**The One Signal Rule.** Signal Blue marks exactly three things: the primary action, the current
selection, and focus. If a blue element is none of those, it is wrong. Accent coverage stays under
10% of any screen; its rarity is what makes an approval button findable.

**The Never-Color-Alone Rule.** No state is communicated by hue alone. Every badge, status and run
outcome carries a word; icons and borders back it up. This is a WCAG 2.2 AA requirement here, not a
preference.

**The Hairline Rule.** Borders are 1px — `hairline` for grouping, `hairline-strong` for the
edge of a control — or they do not exist. Thicker colored borders,
side stripes and double borders are forbidden — the sole exception is the 2px left marker on the
*active* sidebar nav item, which is a selection indicator and must never be copied onto cards,
list rows, callouts or alerts.

## 3. Typography

**Display Font:** Outfit (500/600/700), falling back to Inter and the system stack.
**Body Font:** Inter (400/500/600/700), falling back to `-apple-system`, `BlinkMacSystemFont`,
`Segoe UI`, `Roboto`.
**Label/Mono Font:** none distinct. Labels are Inter at 11px, semibold, `letter-spacing: 0.06em`.

**Character:** a geometric display face for the few headings that name a screen, over a humanist
workhorse that carries everything else — labels, data, buttons, prose. The pairing is a contrast
axis (geometric + humanist), not two lookalike sans faces. Outfit exists to give a screen its
name; it never appears in a button, a table cell, a form label or any interactive control.

### Hierarchy
- **Display** (Outfit, 500, 1.5rem/24px, line-height 1.2): the `<h1>` of a top-level screen, in
  `.page-header`, paired with a screen-identity icon.
- **Headline** (Outfit, 500, 1.25rem/20px, 1.2): section headings inside a screen.
- **Title** (Inter, 500, 0.9375rem/15px, 1.2): card headers (`.ds-card-header h2`), dialog titles.
- **Body** (Inter, 400, 0.8125rem/13px, 1.55): the default. Table cells, list rows, form values,
  paragraphs. Prose blocks cap at 65–75ch; data tables may run denser.
- **Label** (Inter, 600, 0.6875rem/11px, `0.06em`, uppercase): sidebar section labels and table
  column headers only.

### Named Rules
**The Fixed Scale Rule.** The type scale is fixed rem, never `clamp()`. Product UI is viewed at
consistent DPI inside resizable panes; a heading that shrinks with the viewport looks broken, not
responsive. Responsive behavior here is structural (collapse the sidebar, scroll the table), never
fluid type.

**The Uppercase Budget Rule.** Uppercase tracked text exists in exactly two places: sidebar section
labels and table column headers. It is a structural signal for "this labels a group of rows". An
uppercase eyebrow above a section heading is forbidden.

**The Display-Stays-Out Rule.** Outfit names screens and sections. Any control the user can click,
type into or read data from is Inter.

## 4. Elevation

Flat by default, structural shadow by exception. Depth comes from three tonal surfaces plus a 1px
hairline: sidebar (raised) against content (surface), table header (raised) against rows (surface),
hover fill (sunken). A surface sitting *in* the page plane gets a border, not a shadow. A surface
sitting *above* the page plane — dialog, popover, project switcher — gets a shadow, because the
shadow is what says "this is temporarily on top of your work."

Shadows are tinted to the blue surface hue (`rgba(16, 42, 87, …)`) in light theme and to true black
in dark theme. Never a pure-black shadow on a light surface.

### Shadow Vocabulary
- **`shadow-sm`** (`0 1px 2px rgba(16, 42, 87, 0.06)`): the near-invisible seat under `.ds-card`.
  It is the maximum any in-plane surface may carry. When in doubt, drop it and keep the border.
- **`shadow-md`** (`0 4px 10px rgba(16, 42, 87, 0.08)`): transient popovers anchored to a trigger —
  the project switcher, dropdown menus.
- **`shadow-lg`** (`0 12px 28px rgba(16, 42, 87, 0.14)`): modal dialogs, over a
  `rgb(16 18 20 / 55%)` backdrop.

### Named Rules
**The Flat-By-Default Rule.** A surface earns a shadow only by leaving the page plane. Cards, table
wrappers, list containers and panels are flat with a hairline border. If a shadow is being used to
separate two things that are both in the plane, the answer was a border or a tonal shift.

**The No-Nesting Rule.** A shadowed surface never contains another shadowed surface. Nested cards
are always wrong; a card inside a dialog is a card without its shadow.

## 5. Components

Every interactive component ships with all seven states: default, hover, focus-visible, active,
disabled, loading, error. Shipping four of them is shipping a broken component.

### Buttons
- **Shape:** tightly rounded (4px, `--radius-sm`), 1px transparent border reserved so variants can
  swap border color without shifting layout. Padding `4px 8px`, 11–12px semibold label, `inline-flex`
  with a 4px gap for an optional leading icon.
- **Primary:** Signal Blue fill, inverted text. Hover darkens to `color-mix(… 85%, black)`, active to
  72%. One primary per view; if a screen shows two, one of them is secondary.
- **Secondary:** raised surface fill, ink text, hairline border. Hover moves to sunken surface.
- **Tertiary:** transparent with a hairline border and Signal Blue text. Hover fills with the blue wash.
- **Danger:** transparent with Signal-free red text; hover fills at 12% red and turns the border red.
  Destructive actions are never a filled red button by default — the fill is reserved for the confirm
  step inside a dialog.
- **Loading:** `aria-busy="true"`, a 0.75em `currentColor` ring spinner, activation blocked. Under
  `prefers-reduced-motion` the spin slows to 2s rather than disappearing.
- **Disabled:** an explicit muted pair — sunken-surface fill, ink-tertiary label, hairline
  border (4.71:1 light / 4.72:1 dark) — plus `cursor: not-allowed`. Not a transparency of the
  variant: fading the primary button left its label at 1.64:1 against its own faded fill, and
  rendered the brand accent at partial saturation, which this register rules out for inactive
  states. One rule covers every variant; `.ds-button:disabled` outranks `.ds-button-*` on
  specificity regardless of source order.

### Icon Button
- 1.75rem square, transparent, ink-secondary glyph, 4px radius. The dense-table row action, used in
  place of a labeled button when a row has three or more actions. Always carries an accessible name
  and a tooltip. Hover fills sunken and darkens the glyph; focus-visible draws a 2px accent ring at
  1px offset. The danger variant tints the glyph red without adding a fill.

### Chips / Badges
- **Style:** pill (`9999px`), 11px semibold, `1px 8px` padding, no wrapping.
- **Neutral / Info are filled:** sunken surface / blue wash. **Success, warning and error are
  outlined:** transparent fill, 1px semantic border, semantic text. The outline is what keeps a row
  of statuses from turning into a stoplight.
- Text always carries the meaning; the color reinforces it.

### Cards / Containers
- **Corner Style:** 6px (`--radius-md`).
- **Background:** surface, on a raised or sunken page background.
- **Shadow Strategy:** `shadow-sm` only — see Elevation. Prefer none over more.
- **Border:** 1px hairline, all four sides.
- **Internal Padding:** 8px (`--space-2`); the card header sits flush at the top with a 4px gap to
  the body and holds an accent icon plus optional right-aligned actions.
- Cards are for grouping heterogeneous content. A list of like things is a **row list** (a single
  bordered container of hairline-separated rows), not a grid of cards.

### Data Table
- Wrapped in a bordered, 6px-radius, `overflow-x: auto` container so wide tables scroll inside
  themselves and never push the page sideways.
- Header row on raised surface, 11px uppercase tracked label, ink-secondary. Cells at 8px padding,
  body size, `vertical-align: middle`, hairline row separators, no border on the last row.
- Zebra striping is forbidden; the hairline does that job with less noise.

### Inputs / Fields
- **Style:** surface fill, 1px hairline border, 4px radius, `4px 8px` padding, `font: inherit` at
  13px. Native controls (`input`, `select`, `textarea`) are used as-is and styled consistently.
- **Label:** stacked above the field, 12px medium, ink-secondary, in a column with a 4px gap; field
  width capped at `min(100%, 28rem)`.
- **Focus:** global `:focus-visible` — 2px Signal Blue outline at 2px offset. Never removed, never
  replaced by a background-only change.
- **Error:** message rendered adjacent to the field and associated with `aria-describedby`; the
  border turns error-red. Red border alone is not an error state.
- Placeholder text meets 4.5:1; it is never used as a substitute for a label.

### Navigation
- **Sidebar** on raised surface with a hairline right edge; 13rem expanded, 3.25rem collapsed, with a
  collapse toggle at the foot. Items are grouped under uppercase 11px section labels
  (`plan-build`, `automate`, `team-connections`) with hairline dividers.
- **Item:** 12px medium, 4px radius, `4px 8px` padding, ink text with an ink-tertiary Phosphor icon.
  Label truncates with ellipsis; the icon never shrinks.
- **Hover:** sunken fill, icon darkens to ink. **Active (`aria-current="page"`):** surface fill —
  lifting the item out of the tinted sidebar onto the content plane — plus a 2px Signal Blue left
  marker and an accent icon.
- **Collapsed:** the rail shows icons only. Labels and badges are *clipped*, not removed — the
  label is the link's accessible name, so `display: none` would leave each item named only by
  its `title`. Section headings may leave the box tree entirely, since `aria-labelledby`
  computes a name through a hidden subtree.
- **Under 768px:** one horizontally scrolling row, not a wrapped block. Items grow to a 44px
  touch target, groups keep their names and are separated by a vertical rule, the current item
  is scrolled into view, and a gradient mask on the trailing edge says the row continues. The
  2px left marker becomes an inset bottom rule — a left edge reads as selection down a column
  and as a stray line across a row.
- **Topbar** holds the project switcher (a popover on `shadow-md`, with `aria-selected` marking the
  current project), the theme control and the language switcher.

### Route Loading & Failure

A screen's code arrives when its route is first visited, so a route has two states the shell
owns before the screen exists.

- **Loading:** a skeleton that holds the screen's real height — a title bar, three body bars,
  the last one short. Never a one-line "Loading…", which collapses the content column and
  bounces the page as the chunk lands.
- **Failure:** a bordered error surface inside the content column, with the shell, its
  navigation and its sign-out control still standing. Two recoveries, because the causes
  differ: a chunk that is no longer on the server (the shape of a deploy landing mid-session,
  since chunk names are hashed) offers **Reload**, since retrying the same import cannot
  succeed; any other render failure offers **Try again**, which re-renders in place. The
  failure clears on navigation, so a broken screen does not follow the user around.

### Empty State
- Centered column: ink-tertiary icon, one sentence of ink-secondary text, one optional action button,
  on the dashed `.state-empty` treatment. The sentence teaches the next step ("Create your first
  board to organize tasks"), never "No data."

### Dialog
- `min(30rem, 100%)` wide, 8px radius, 12px padding, `shadow-lg`, scrolls internally at
  `calc(100vh - 24px)`, over a `rgb(16 18 20 / 55%)` backdrop. Actions right-aligned, wrapping, with
  8px gaps and the primary action last.
- Modals are the last resort, not the first thought. Inline editing, an expandable row and a side
  panel all come before a modal. Reserve them for destructive confirmation and for a decision that
  genuinely must block.

### AI Proposal (signature pattern)
Anything generated by AI renders as a *proposal*, visually distinct from committed content: an
outlined info badge naming the model, the content at body weight on the standard surface, and an
explicit accept/reject pair (primary + tertiary). Never rendered in the same weight as a fact the
user authored, never auto-applied, never decorated with sparkles or a gradient. The approval control
and the provenance are part of the component, not an afterthought elsewhere on the page.

## 6. Do's and Don'ts

### Do:
- **Do** keep Signal Blue (`#1868db` / `#5b9df0`) to primary action, current selection and focus —
  under 10% of any screen.
- **Do** separate in-plane surfaces with a 1px hairline (`#cddcf3` / `#262b31`) and a tonal shift;
  reserve shadow for things that leave the plane.
- **Do** pair every status color with a word. A green dot alone is not a status.
- **Do** use the fixed rem type scale. Headings are 1.25–1.5rem, body is 0.8125rem, and both stay
  put at every viewport.
- **Do** give every component its full state set: default, hover, focus-visible, active, disabled,
  loading, error.
- **Do** render AI output as an explicit proposal with an accept/reject path and visible provenance.
- **Do** ship every string in `pt-BR` and `en-US`, and verify the longer of the two doesn't truncate
  or overflow.
- **Do** honor `prefers-reduced-motion: reduce` on every transition — the reduced path is a crossfade
  or an instant change (transitions drop to 1ms; the button spinner slows to 2s), never a removed
  affordance.
- **Do** verify both themes against WCAG 2.2 AA before shipping: body ≥ 4.5:1, large text ≥ 3:1, UI
  boundaries and focus ring ≥ 3:1.
- **Do** teach the interface in empty states.
- **Do** give a disabled control an explicit muted pair, never a transparency of its enabled self.
- **Do** name every stacking layer from the `--z-*` scale.
- **Do** split routes: a screen's code arrives when its route is first visited, not on first paint.
- **Do** put an error boundary around anything lazily loaded, and tell a stale chunk apart from
  a render bug — one needs a reload, the other a retry.
- **Do** restate every selected state under `@media (forced-colors: active)`. Selection here is
  carried by a fill, and forced-colors replaces fills with system colours.
- **Do** name a list with `aria-labelledby` pointing at a plain element. A heading in the shell
  chrome lands before the page's `<h1>` and inverts the outline.

### Don't:
- **Don't** build "Jira/enterprise heavy": chaotic density, deep nested menus, corporate gray with no
  hierarchy, configuration surfaced before the work. This is the project's named anti-reference.
- **Don't** ship generic SaaS decoration — hero-metric templates, identical card grids, gradient
  text (`background-clip: text`), purple-blue gradients, 3D illustrations.
- **Don't** frame AI as autonomous: no chat-dominated screens, no sparkles on affordances, no copy
  implying the system acted on its own.
- **Don't** clone a competitor's visual system literally. Borrow the principle (Linear's calm
  density, Stripe's legible data, Height's confident blue), not the surface.
- **Don't** use a colored side stripe (`border-left`/`border-right` > 1px) on cards, list rows,
  callouts or alerts. The 2px accent marker on the active sidebar item is the single sanctioned
  exception, and it does not generalize.
- **Don't** nest a card inside a card, or a shadow inside a shadow.
- **Don't** put Outfit in a button, table cell, form label, badge or any interactive control.
- **Don't** add an uppercase tracked eyebrow above section headings. Uppercase is reserved for
  sidebar section labels and table column headers.
- **Don't** use `clamp()` on UI type, or any fluid type scale.
- **Don't** set body text in ink-tertiary (`#6b7280` / `#8b95a6`). It is metadata weight; at body
  size it reads as disabled and sits at the contrast floor.
- **Don't** reach for a modal first. Exhaust inline editing, expandable rows and side panels.
- **Don't** animate anything that doesn't communicate state. No page-load choreography, no scroll
  reveals, no decorative motion. 100–200ms, ease-in-out, and done.
- **Don't** replace a native form control with a custom one for flavor, or restyle the scrollbar.
- **Don't** remove or restyle away the `:focus-visible` outline.
- **Don't** use `--color-accent` as text on `--color-accent-secondary`; that pairing is 4.11:1.
  `--color-accent-strong` exists for exactly this.
- **Don't** give a text field the grouping hairline as its only edge — that is a 1.4:1 boundary
  on a control whose fill already matches the page.
- **Don't** hide a control's own label with `display: none`; clip it, or the control loses its
  accessible name.
- **Don't** write a raw `z-index` for anything that layers above the page.
- **Don't** reach for `forced-color-adjust: none`. Restate the state in something the mode
  keeps, rather than opting out of the user's palette.
- **Don't** let a preference control (locale, theme) claim a row of its own on a phone. Clip
  its label and let an icon carry it — but keep the label in the accessibility tree, since it
  is the control's name.
