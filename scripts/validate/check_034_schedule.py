"""Feature 034 — task schedule fields. Fully live: no external boundary."""
from __future__ import annotations

from check_004_rbac import _bootstrap
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("034 task-schedule-fields")
    owner, _org, _workspace, project = _bootstrap(suffix, "t34owner")

    board = owner.post(f"/projects/{project['id']}/boards", {"name": "Schedule Board"})[1]
    column_id = board["columns"][0]["id"]
    task = owner.post(
        f"/boards/{board['id']}/tasks", {"column_id": column_id, "title": "Planejada"}
    )[1]

    report.check(
        "new task defaults: no dates, milestone false, progress 0",
        task.get("start_date") is None and task.get("milestone") is False and task.get("progress") == 0,
        f"task={ {k: task.get(k) for k in ('start_date', 'estimate_days', 'milestone', 'progress')} }",
    )

    status, updated, _ = owner.patch(
        f"/tasks/{task['id']}",
        {"start_date": "2026-09-01", "due_date": "2026-09-10", "estimate_days": 3.5,
         "milestone": True, "progress": 40},
    )
    report.expect_status("patching all schedule fields succeeds", status, 200, updated)
    status, detail, _ = owner.get(f"/tasks/{task['id']}")
    report.check(
        "detail reflects all schedule fields",
        detail.get("start_date") == "2026-09-01" and detail.get("estimate_days") == 3.5
        and detail.get("milestone") is True and detail.get("progress") == 40,
        f"detail={ {k: detail.get(k) for k in ('start_date', 'due_date', 'estimate_days', 'milestone', 'progress')} }",
    )

    status, invalid, _ = owner.patch(f"/tasks/{task['id']}", {"start_date": "2026-09-11"})
    report.expect_status("start_date after due_date is rejected", status, 400, invalid)
    report.check("rejection names invalid_schedule", "invalid_schedule" in str(invalid), f"body={invalid!r}")

    status, out_of_range, _ = owner.patch(f"/tasks/{task['id']}", {"progress": 101})
    report.expect_status("progress above 100 is rejected", status, 422, out_of_range)

    status, bad_estimate, _ = owner.patch(f"/tasks/{task['id']}", {"estimate_days": 0})
    report.expect_status("estimate_days zero is rejected", status, 400, bad_estimate)

    last = max(board["columns"], key=lambda c: c["position"])
    status, _moved, _ = owner.post(
        f"/tasks/{task['id']}/move", {"column_id": last["id"], "position": "zz"}
    )
    report.expect_status("moving the task still works", status, 200, _moved)
    status, after_move, _ = owner.get(f"/tasks/{task['id']}")
    report.check(
        "progress unchanged by the move (FR-005 — no implicit automation)",
        after_move.get("progress") == 40,
        f"progress={after_move.get('progress')!r}",
    )

    return report, {}
