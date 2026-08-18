"""Feature 005 — i18n, Theme & Design System.

Mirrors specs/005-i18n-theme-design-system/quickstart.md sections 1-2 (the API-observable
half: persistence of locale/theme preference). Sections 2 steps 1-2/6-9, 3 and 4 are
client-only rendering behavior (live re-render with no reload, OS theme following, focus ring,
responsive layout, computed CSS var resolution) that no HTTP probe can observe — those stay
`report.skip(...)` with a pointer to the manual browser steps in quickstart.md, same convention
already used elsewhere in this harness for non-HTTP-observable scenarios.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from harness import Report, Session

PASSWORD = "Str0ng!Pass"


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("005 i18n-theme-design-system")
    user = new_verified_user(suffix, "t5user")

    # --- 1. Language switch (US1) ---

    status, prefs, _ = user.get("/users/me/preferences")
    report.expect_status("get preferences returns 200", status, 200, prefs)
    report.check(
        "a fresh user gets default locale en-US and theme system (FR-002)",
        (prefs or {}).get("locale") == "en-US" and (prefs or {}).get("theme") == "system",
        f"prefs={prefs!r}",
    )

    status, updated, _ = user.put("/users/me/preferences", {"locale": "pt-BR"})
    report.expect_status("switching locale to pt-BR returns 200", status, 200, updated)
    report.check(
        "locale switch is persisted immediately (FR-003)",
        (updated or {}).get("locale") == "pt-BR",
        f"updated={updated!r}",
    )

    # Re-read on the same authenticated session to confirm the write was durable (server-side
    # persistence is what's HTTP-observable; simulating a literal browser reload is out of reach
    # for this harness — see the US1 AS1 skip below for that half of FR-003).
    status, reread, _ = user.get("/users/me/preferences")
    report.expect_status("re-reading preferences after reload returns 200", status, 200, reread)
    report.check(
        "locale preference survives a reload (FR-003 persistence)",
        (reread or {}).get("locale") == "pt-BR",
        f"reread={reread!r}",
    )

    status, bad_locale, _ = user.put("/users/me/preferences", {"locale": "fr-FR"})
    report.expect_status(
        "an unsupported locale value is rejected", status, 422, bad_locale
    )

    report.skip(
        "visible text re-renders in the selected language with no reload, no state loss (US1 AS1)",
        "client-side rendering behavior — manual browser check per quickstart.md section 1",
    )
    report.skip(
        "user-generated content (e.g. a Project name) is never mistranslated on switch (US1 AS4)",
        "client-side rendering behavior — manual browser check",
    )

    # --- 2. Theme switch (US2) ---

    status, theme_updated, _ = user.put("/users/me/preferences", {"theme": "dark"})
    report.expect_status("switching theme to dark returns 200", status, 200, theme_updated)
    report.check(
        "theme switch is persisted immediately",
        (theme_updated or {}).get("theme") == "dark",
        f"theme_updated={theme_updated!r}",
    )
    report.check(
        "updating theme alone leaves the previously set locale untouched",
        (theme_updated or {}).get("locale") == "pt-BR",
        f"theme_updated={theme_updated!r}",
    )

    status, bad_theme, _ = user.put("/users/me/preferences", {"theme": "midnight"})
    report.expect_status("an unsupported theme value is rejected", status, 422, bad_theme)

    status, theme_reread, _ = user.get("/users/me/preferences")
    report.expect_status("re-reading theme preference returns 200", status, 200, theme_reread)
    report.check(
        "theme preference survives a reload (persisted, mirrors FR-003 for theme)",
        (theme_reread or {}).get("theme") == "dark",
        f"theme_reread={theme_reread!r}",
    )

    report.skip(
        "app defaults to OS light/dark preference when no explicit theme is set (US2 AS1)",
        "client-side rendering behavior — manual browser check",
    )
    report.skip(
        "explicit theme selection overrides subsequent OS theme changes (US2 AS2)",
        "client-side rendering behavior — manual browser check",
    )
    report.skip(
        "visible focus ring meets contrast in both themes (US2 AS4, Constitution XIV)",
        "client-side rendering behavior — manual browser check",
    )

    # --- 3. Application shell (US3) ---
    report.skip(
        "shell shows Org/Workspace/Project context and all PRD §5 nav items (US3 AS1)",
        "client-side rendering behavior — manual browser check",
    )
    report.skip(
        "shell adapts at tablet viewport width, no nav item silently hidden (US3 AS2)",
        "client-side rendering behavior — manual browser check",
    )
    report.skip(
        "not-yet-implemented nav items are visibly marked, not broken links (US3 AS4)",
        "client-side rendering behavior — manual browser check",
    )

    # --- 4. Design tokens (US4) ---
    report.skip(
        "primitives resolve styles from CSS custom properties, not literal colors (US4)",
        "requires devtools inspection — manual browser check",
    )

    # Requires no session — anonymous preference reads must not be allowed.
    anon = Session("t5anon")
    status, anon_body, _ = anon.get("/users/me/preferences")
    report.expect_status("anonymous preferences read requires authentication", status, 401, anon_body)

    return report, {}
