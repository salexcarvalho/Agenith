# Quickstart: i18n, Theme & Design System

Validates the acceptance scenarios in `spec.md` end-to-end. Run from repo root (`make dev-up`),
open `http://localhost:${AGENITH_WEB_PORT:-5173}` in a browser, plus a couple of API-level checks.

## 1. Language switch (US1)

1. Log in (002's flow). Note the current screen's text is in the browser-detected/default locale.
2. Use the shell's language switcher to select the other locale.
3. **Expected**: every visible system UI string (header, nav labels, buttons) updates immediately,
   no page reload, current Organization/Workspace/Project context unchanged.
4. Reload the page (or log in from a different browser session).
5. **Expected**: the previously selected locale is still active (persisted, FR-003).

```bash
curl -s -X GET http://localhost:8000/users/me/preferences -b cookies.txt
# -> 200 {"locale":"pt-BR","theme":"system"}  (after step 2 above)
```

## 2. Theme switch (US2)

1. With OS set to light mode, load the app with no saved theme preference.
2. **Expected**: app renders in light theme (follows system, FR-006).
3. Explicitly select "Dark" in the shell.
4. Change the OS to dark mode (if not already), then back to light.
5. **Expected**: app stays in Dark throughout — explicit selection overrides OS changes (FR-007).
6. Select "System" again, then toggle the OS theme.
7. **Expected**: app follows the OS change live, no reload (FR-007).
8. Tab through any interactive element.
9. **Expected**: visible focus ring in both themes (FR-012).

## 3. Application shell (US3)

1. Load the app with access to at least one Project (003's data).
2. **Expected**: sidebar/topbar show current Organization/Workspace/Project context; all PRD §5
   nav items (Overview, Brainstorm, Ideas, Boards, Tasks, AI/Assistance, Runs/Activity, Members,
   Integrations, Files, Settings) are visible.
3. Resize the browser to a tablet width (~768–1024px).
4. **Expected**: layout adapts (e.g., collapsible sidebar), all nav items still reachable.
5. Click a nav item for a feature not yet implemented (e.g., Boards, before 007 ships).
6. **Expected**: visibly marked "not yet available" (FR-011), not a broken link/404.

## 4. Design tokens (US4)

1. Inspect the reference primitive (e.g., a button) in browser devtools.
2. **Expected**: its computed styles resolve from `var(--color-...)` custom properties, not
   literal hardcoded colors.
3. Switch theme; **expected**: the primitive's appearance updates without any JS re-render of its
   own styling logic (pure CSS variable resolution).

## Cleanup

```bash
rm -f cookies.txt
```
