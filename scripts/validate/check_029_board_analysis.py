"""Feature 029 — AI Board Analysis.

Mirrors specs/029-ai-board-analysis/quickstart.md against the live stack, with one honest
limitation: the live API calls real provider URLs, so the happy path (a proposal coming
back) cannot run without a real key. What IS validated live: every cost-free guard, the
run/proposal lifecycle up to the provider boundary (a fake key produces a failed run and
no partial proposal), and the RBAC boundaries. The full happy path (proposal → rename →
apply → supersession) is covered by 13 integration tests with a stubbed transport
(tests/brainstorm/test_{trigger,apply}_analysis*.py, test_analysis_supersession.py).
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("029 board-analysis")
    owner, org, _workspace, project = _bootstrap(suffix, "t29owner")
    project_id = project["id"]

    owner.patch(f"/projects/{project_id}/agents/enablements/idea-analyst", {"enabled": True})

    # --- Guard: empty board, before any run/cost (FR-015) ---
    status, body, _ = owner.post(f"/projects/{project_id}/brainstorm/analyses")
    report.expect_status("empty board is rejected", status, 400, body)
    report.check(
        "rejection names board_empty",
        "board_empty" in str(body),
        f"body={body!r}",
    )

    # --- Guard: no enabled model (FR-016) ---
    status, idea, _ = owner.post(f"/projects/{project_id}/ideas", {"title": "Analyze me"})
    status, card, _ = owner.post(
        f"/projects/{project_id}/brainstorm/cards",
        {"position_x": 0, "position_y": 0, "idea": {"mode": "existing", "idea_id": (idea or {}).get("id")}},
    )
    report.expect_status("card created", status, 201, card)

    status, body, _ = owner.post(f"/projects/{project_id}/brainstorm/analyses")
    report.expect_status("no enabled model is rejected", status, 422, body)
    report.check("rejection names no_model_configured", "no_model_configured" in str(body), f"body={body!r}")
    status, runs, _ = owner.get(f"/projects/{project_id}/agents/runs")
    report.check("no run was created by rejected triggers", runs == [], f"runs={runs!r}")

    # --- Provider boundary: fake key -> failed run, no partial proposal ---
    owner.post(
        f"/organizations/{org['id']}/ai/providers/openai/credential",
        {"api_key": "sk-" + "a" * 40},
    )
    status, entry, _ = owner.post(
        f"/organizations/{org['id']}/ai/catalog",
        {"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
    )
    owner.patch(f"/organizations/{org['id']}/ai/catalog/{(entry or {}).get('id')}", {"enabled": True})

    status, body, _ = owner.post(f"/projects/{project_id}/brainstorm/analyses")
    report.expect_status("a dead provider fails the trigger at the gateway boundary", status, 502, body)
    status, current, _ = owner.get(f"/projects/{project_id}/brainstorm/analyses/current")
    report.expect_status("no applicable proposal exists after the failure", status, 404, current)
    status, runs, _ = owner.get(f"/projects/{project_id}/agents/runs")
    report.check(
        "the failed attempt is a traceable failed run",
        isinstance(runs, list) and len(runs) == 1 and runs[0].get("status") == "failed",
        f"runs={runs!r}",
    )

    # --- RBAC: viewer reads, cannot trigger (quickstart scenario 4) ---
    viewer = new_verified_user(suffix, "t29viewer")
    _onboard(owner, project_id, viewer, "VIEWER")
    status, body, _ = viewer.post(f"/projects/{project_id}/brainstorm/analyses")
    report.check("a VIEWER cannot trigger an analysis", status in (403, 404), f"status={status}")
    status, body, _ = viewer.get(f"/projects/{project_id}/brainstorm/analyses/current")
    report.check("a VIEWER may read the (absent) current proposal", status == 404, f"status={status}")

    report.skip(
        "happy path (proposal → rename → apply → supersession) against a live provider",
        "requires a real provider key; covered by 13 stubbed-transport integration tests "
        "(test_trigger_analysis*.py, test_apply_analysis*.py, test_analysis_supersession.py)",
    )
    return report, {}
