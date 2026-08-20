"""Feature 035 — Gantt view. API side fully live (bulk board dependency edges)."""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("035 gantt-view")
    owner, _org, _workspace, project = _bootstrap(suffix, "t35owner")

    board = owner.post(f"/projects/{project['id']}/boards", {"name": "Gantt Board"})[1]
    column_id = board["columns"][0]["id"]

    def task(title):
        return owner.post(f"/boards/{board['id']}/tasks", {"column_id": column_id, "title": title})[1]

    a, b = task("A"), task("B")
    owner.post(f"/tasks/{a['id']}/dependencies", {"blocked_task_id": b["id"]})

    other = owner.post(f"/projects/{project['id']}/boards", {"name": "Other"})[1]
    x = owner.post(f"/boards/{other['id']}/tasks", {"column_id": other["columns"][0]["id"], "title": "X"})[1]
    y = owner.post(f"/boards/{other['id']}/tasks", {"column_id": other["columns"][0]["id"], "title": "Y"})[1]
    owner.post(f"/tasks/{x['id']}/dependencies", {"blocked_task_id": y["id"]})

    status, edges_body, _ = owner.get(f"/boards/{board['id']}/dependencies")
    report.expect_status("board dependency edges read returns 200", status, 200, edges_body)
    edges = {(e["blocking_task_id"], e["blocked_task_id"]) for e in edges_body.get("edges", [])}
    report.check(
        "edges are exactly this board's (other board excluded)",
        edges == {(a["id"], b["id"])},
        f"edges={edges!r}",
    )

    status, patched, _ = owner.patch(
        f"/tasks/{a['id']}", {"start_date": "2026-09-01", "due_date": "2026-09-05", "progress": 40}
    )
    report.expect_status("scheduling a task for the timeline succeeds", status, 200, patched)
    status, listed, _ = owner.get(f"/boards/{board['id']}/tasks")
    scheduled = [t for t in listed if t.get("start_date")]
    report.check(
        "board tasks read carries the schedule fields the Gantt renders",
        len(scheduled) == 1 and scheduled[0]["progress"] == 40,
        f"scheduled={scheduled!r}",
    )

    outsider = new_verified_user(suffix, "t35outsider")
    status, hidden, _ = outsider.get(f"/boards/{board['id']}/dependencies")
    report.expect_status("non-member reading edges gets 404 (non-enumeration)", status, 404, hidden)

    return report, {}
