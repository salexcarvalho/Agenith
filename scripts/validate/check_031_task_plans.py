"""Feature 031 — Spec Task Generation.

Same live/stubbed split as 029/030: guards and RBAC run live; the AI path needs a real
provider key and is covered by 10 stubbed-transport integration tests
(tests/tasks/test_task_plan_*.py).
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("031 task-plans")
    owner, _org, _workspace, project = _bootstrap(suffix, "t31owner")
    project_id = project["id"]

    status, idea, _ = owner.post(f"/projects/{project_id}/ideas", {"title": "Planejar tarefas"})
    idea_id = (idea or {}).get("id")

    # --- Guard: no current specification (FR-001) ---
    status, body, _ = owner.post(f"/projects/{project_id}/ideas/{idea_id}/task-plans")
    report.expect_status("an idea without a current specification is rejected", status, 409, body)
    report.check(
        "rejection names no_current_specification",
        "no_current_specification" in str(body),
        f"body={body!r}",
    )
    status, runs, _ = owner.get(f"/projects/{project_id}/agents/runs")
    report.check("no run was created by the rejected generation", runs == [], f"runs={runs!r}")

    # --- Reads are membership-shielded ---
    status, plans, _ = owner.get(f"/projects/{project_id}/ideas/{idea_id}/task-plans")
    report.expect_status("plan listing returns 200 for a member", status, 200, plans)
    report.check("no plans exist yet", plans == [], f"plans={plans!r}")

    # --- RBAC ---
    viewer = new_verified_user(suffix, "t31viewer")
    _onboard(owner, project_id, viewer, "VIEWER")
    status, body, _ = viewer.post(f"/projects/{project_id}/ideas/{idea_id}/task-plans")
    report.check("a VIEWER cannot generate a plan", status in (403, 404), f"status={status}")
    status, body, _ = viewer.get(f"/projects/{project_id}/ideas/{idea_id}/task-plans")
    report.expect_status("a VIEWER can read plan listings", status, 200, body)

    outsider = new_verified_user(suffix, "t31outsider")
    status, body, _ = outsider.get(f"/projects/{project_id}/ideas/{idea_id}/task-plans")
    report.check("a non-member sees nothing", status == 404, f"status={status}")

    report.skip(
        "AI path (generate → review → apply → tasks with spec refs) against a live provider",
        "requires a real provider key plus a current specification (030's live limitation "
        "cascades); covered by 10 stubbed-transport integration tests (test_task_plan_*.py)",
    )
    return report, {}
