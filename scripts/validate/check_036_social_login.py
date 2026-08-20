"""Feature 036 — Google social login.

Live env has no GOOGLE_OAUTH_* configured, which IS a spec state (US2): both routes must
answer a uniform 503 with zero side effects. The full code-flow variants (create/link/return,
state replay, provider failure) require the provider and are covered by
apps/api/tests/identity/test_social_login.py with a stubbed transport.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("036 google-social-login")
    owner, _org, _workspace, _project = _bootstrap(suffix, "t36owner")

    status, start, _ = owner.post("/auth/google/start")
    report.expect_status("start without provider config answers 503", status, 503, start)
    report.check(
        "rejection names social_login_unavailable",
        "social_login_unavailable" in str(start),
        f"body={start!r}",
    )

    status, callback, _ = owner.post(
        "/auth/google/callback", {"state": "live-state", "code": "live-code"}
    )
    report.expect_status("callback without provider config answers 503", status, 503, callback)

    report.skip(
        "full code flow (create/link/return), state single-use, provider failure paths",
        "requires real GOOGLE_OAUTH_* credentials; covered by apps/api/tests/identity/"
        "test_social_login.py with the transport stubbed at the adapter boundary",
    )
    return report, {}
