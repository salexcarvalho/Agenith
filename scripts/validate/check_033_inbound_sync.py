"""Feature 033 — GitHub inbound sync.

Same live/stubbed split as check_016/check_032: establishing a GitHub connection requires a
real outbound call, and the webhook secret can only be set on an active connection, so every
signed-delivery path (mirror, dedup, divergence, auto-move) is a documented gap covered by
apps/api/tests/integrations/github/test_webhook_*.py via MockTransport + TestClient-signed
payloads. Fully testable live: the uniform 401 on the public endpoint (secret absent), the
no-connection guard on secret rotation, sync-settings defaults/validation and their RBAC.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("033 github-inbound-sync")
    owner, org, _workspace, project = _bootstrap(suffix, "t33owner")
    org_id, project_id = org["id"], project["id"]

    # --- Public webhook endpoint: uniform 401, zero enumeration ---
    status, unauthorized, _ = owner.post(
        f"/webhooks/github/{org_id}",
        {"action": "closed"},
        headers={
            "X-GitHub-Event": "issues",
            "X-GitHub-Delivery": f"live-{suffix}",
            "X-Hub-Signature-256": "sha256=deadbeef",
        },
    )
    report.expect_status(
        "unverifiable delivery (no secret configured) is rejected 401", status, 401, unauthorized
    )

    status, missing_headers, _ = owner.post(f"/webhooks/github/{org_id}", {"action": "closed"})
    report.expect_status("delivery without GitHub headers is rejected 401", status, 401, missing_headers)

    # --- Webhook secret requires an active connection ---
    status, no_conn, _ = owner.put(
        f"/organizations/{org_id}/integrations/github/webhook-secret",
        {"secret": "whsec-0123456789abcdef"},
    )
    report.expect_status("setting a webhook secret with no active connection is rejected", status, 400, no_conn)
    report.check("rejection names no_active_connection", "no_active_connection" in str(no_conn), f"body={no_conn!r}")

    # --- Sync settings: default OFF, validation, RBAC ---
    status, defaults, _ = owner.get(f"/projects/{project_id}/github/sync-settings")
    report.expect_status("sync settings read returns 200", status, 200, defaults)
    report.check(
        "auto-move defaults to OFF with no target column (ADR-0014 §3)",
        defaults.get("auto_move_on_issue_close") is False and defaults.get("target_column_id") is None,
        f"defaults={defaults!r}",
    )

    status, invalid, _ = owner.put(
        f"/projects/{project_id}/github/sync-settings",
        {"auto_move_on_issue_close": True, "target_column_id": "00000000-0000-0000-0000-000000000099"},
    )
    report.expect_status("enabling auto-move with a foreign column is rejected", status, 400, invalid)
    report.check("rejection names invalid_target_column", "invalid_target_column" in str(invalid), f"body={invalid!r}")

    board = owner.post(f"/projects/{project_id}/boards", {"name": "Sync Board"})[1]
    done_column = max(board["columns"], key=lambda c: c["position"])
    status, enabled, _ = owner.put(
        f"/projects/{project_id}/github/sync-settings",
        {"auto_move_on_issue_close": True, "target_column_id": done_column["id"]},
    )
    report.expect_status("enabling auto-move with a real column succeeds", status, 200, enabled)
    report.check(
        "settings echo the enabled state", enabled.get("auto_move_on_issue_close") is True, f"body={enabled!r}"
    )

    viewer = new_verified_user(suffix, "t33viewer")
    _onboard(owner, project_id, viewer, "VIEWER")
    status, forbidden, _ = viewer.put(
        f"/projects/{project_id}/github/sync-settings", {"auto_move_on_issue_close": False}
    )
    report.expect_status("a VIEWER changing sync settings is rejected", status, 403, forbidden)

    report.skip(
        "signed mirror deliveries, dedup, divergence and the auto-move policy paths",
        "the webhook secret can only be set on an active connection, which requires a real "
        "GitHub call to establish; covered by apps/api/tests/integrations/github/"
        "test_webhook_mirror.py and test_webhook_automove.py with TestClient-signed payloads",
    )

    return report, {}
