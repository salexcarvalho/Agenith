"""Feature 011 — AI Gateway, Usage & Cost.

Mirrors specs/011-ai-gateway-usage-cost/quickstart.md scenarios 1-4, restricted to what's
reachable purely over HTTP. A genuine successful invocation (and everything downstream of it —
cost-estimate population, dashboard totals from real usage) requires a live provider round-trip;
the only fake-transport injection point (`gateway.invoke(..., transport=...)`) is a Python-level
seam the backend's own pytest suite uses (`monkeypatch`), not reachable from outside the process.
Per explicit user direction, this script does not make any real third-party AI provider calls —
those scenarios are marked `report.skip(...)` with the gap written to tasks.md, not silently
treated as passing.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap
from check_003_tenancy import new_verified_user
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("011 ai-gateway-usage-cost")
    owner, org, workspace, project = _bootstrap(suffix, "t11owner")
    org_id, workspace_id, project_id = org["id"], workspace["id"], project["id"]
    owner_id = owner.get("/users/me")[1]["id"]
    owner.patch(f"/workspaces/{workspace_id}/members/{owner_id}", {"role": "OWNER"})

    # --- Scenario 1 step 2 + Scenario 2 step 2: ineligible model is rejected pre-dispatch ---
    status, rejected, _ = owner.post(
        f"/projects/{project_id}/ai/invoke",
        {"provider": "openai", "model_id": "not-in-any-catalog", "messages": [{"role": "user", "content": "hi"}]},
    )
    report.expect_status("invoking a model absent from the catalog is rejected", status, 403, rejected)
    report.check("rejection names model_not_eligible", "model_not_eligible" in str(rejected), f"body={rejected!r}")

    status, usage, _ = owner.get(f"/projects/{project_id}/ai/usage")
    report.expect_status("usage query returns 200", status, 200, usage)
    report.check(
        "a rejected (pre-dispatch) invocation creates zero usage records (FR-007)",
        (usage or {}).get("records") == [],
        f"usage={usage!r}",
    )

    # --- Scenario 2 step 4: usage query requires Project access ---
    outsider = new_verified_user(suffix, "t11outsider")
    status, outsider_usage, _ = outsider.get(f"/projects/{project_id}/ai/usage")
    report.expect_status(
        "a user without Project access querying usage gets 404", status, 404, outsider_usage
    )

    # --- Scenario 3 step 1: pricing metadata CRUD ---
    status, pricing, _ = owner.post(
        f"/organizations/{org_id}/ai/pricing",
        {"provider": "openai", "model_id": "gpt-4.1", "input_token_rate": 0.000002, "output_token_rate": 0.000008},
    )
    report.expect_status("setting pricing metadata returns 201", status, 201, pricing)

    status, pricing_list, _ = owner.get(f"/organizations/{org_id}/ai/pricing")
    report.expect_status("listing pricing metadata returns 200", status, 200, pricing_list)
    listed = next((p for p in (pricing_list or {}).get("entries", []) if p["model_id"] == "gpt-4.1"), None)
    report.check("the set pricing entry is listed back", listed is not None, f"listed={listed!r}")

    # --- Scenario 4: Dashboard shape + access control ---
    status, dashboard, _ = owner.get(f"/organizations/{org_id}/ai/usage-dashboard?scope=project&scope_id={project_id}")
    report.expect_status("usage dashboard (project scope) returns 200", status, 200, dashboard)
    report.check(
        "dashboard has the documented shape even with zero usage",
        (dashboard or {}).get("total_by_provider") == []
        and (dashboard or {}).get("total_estimated_cost") == 0
        and "cost_is_estimate" in (dashboard or {}),
        f"dashboard={dashboard!r}",
    )

    status, outsider_dashboard, _ = outsider.get(f"/organizations/{org_id}/ai/usage-dashboard")
    report.expect_status(
        "a user without Organization access querying the dashboard gets 404", status, 404, outsider_dashboard
    )

    report.skip(
        "a successful invocation returns normalized content/finish_reason and creates exactly one usage record (Scenario 1 step 1, Scenario 2 step 1)",
        "requires a live provider round-trip — no HTTP-reachable fake-transport hook exists; user chose to skip external calls",
    )
    report.skip(
        "a simulated provider failure returns a normalized 502 and a failure-status usage record (Scenario 1 step 3, Scenario 2 step 3)",
        "requires a live provider round-trip (even a rejected auth attempt is a real outbound call); user chose to skip external calls",
    )
    report.skip(
        "estimated_cost populates once pricing exists, stays null without it, and is frozen at record-creation time (Scenario 3 steps 2-4)",
        "requires a successful invocation to produce a real usage record to price",
    )

    return report, {}
