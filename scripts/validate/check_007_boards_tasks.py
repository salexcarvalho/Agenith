"""Feature 007 — Boards & Tasks.

Mirrors specs/007-boards-tasks/quickstart.md sections 1-5.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap
from harness import Report


def _column(columns: list[dict], name: str) -> dict:
    return next(c for c in columns if c["name"] == name)


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("007 boards-tasks")
    owner, _org, _workspace, project = _bootstrap(suffix, "t7owner")
    project_id = project["id"]

    # --- 1. Create a board and manage columns (US1) ---
    status, board, _ = owner.post(f"/projects/{project_id}/boards", {"name": "Sprint Board"})
    report.expect_status("create board returns 201", status, 201, board)
    columns = (board or {}).get("columns", [])
    report.check(
        "board is created with the 5-column default template",
        [c["name"] for c in columns] == ["Backlog", "To Do", "In Progress", "Review", "Done"],
        f"columns={columns!r}",
    )
    board_id = (board or {}).get("id")
    done_column_id = _column(columns, "Done")["id"]
    todo_column_id = _column(columns, "To Do")["id"]
    in_progress_column = _column(columns, "In Progress")

    status, _, _ = owner.delete(f"/boards/{board_id}/columns/{done_column_id}")
    report.expect_status("deleting an empty column succeeds", status, 200)

    # --- 2. Create and edit a task (US2) ---
    status, task, _ = owner.post(
        f"/boards/{board_id}/tasks",
        {"column_id": todo_column_id, "title": "Set up CI", "priority": "HIGH"},
    )
    report.expect_status("create task returns 201", status, 201, task)
    task_id = (task or {}).get("id")

    status, updated_task, _ = owner.patch(
        f"/tasks/{task_id}", {"due_date": "2026-08-20", "labels": ["infra"]}
    )
    report.expect_status("editing task due_date/labels returns 200", status, 200, updated_task)
    report.check(
        "due_date and labels are persisted",
        (updated_task or {}).get("due_date") == "2026-08-20"
        and (updated_task or {}).get("labels") == ["infra"],
        f"updated_task={updated_task!r}",
    )

    # --- 3. Move task, hit WIP limit (US3) ---
    # PATCH /boards/{id}/columns requires `name` on every item per contracts/boards-tasks-api.md
    # (partial update by id — only listed columns change, but each listed item is a full record,
    # not a sparse patch). quickstart.md's example omits it; verified live below.
    status, no_name, _ = owner.patch(
        f"/boards/{board_id}/columns", {"columns": [{"id": in_progress_column["id"], "wip_limit": 1}]}
    )
    report.expect_status(
        "quickstart's literal WIP-limit example (no `name`) is rejected — doc needs `name` too",
        status, 422, no_name,
    )

    status, wip_set, _ = owner.patch(
        f"/boards/{board_id}/columns",
        {"columns": [{"id": in_progress_column["id"], "name": in_progress_column["name"], "wip_limit": 1}]},
    )
    report.expect_status("setting WIP limit with `name` included returns 200", status, 200, wip_set)

    status, moved, _ = owner.post(
        f"/tasks/{task_id}/move", {"column_id": in_progress_column["id"], "position": "m"}
    )
    report.expect_status("moving the 1st task into the WIP-limited column returns 200", status, 200, moved)

    status, task2, _ = owner.post(
        f"/boards/{board_id}/tasks", {"column_id": todo_column_id, "title": "Second task"}
    )
    report.expect_status("create second task returns 201", status, 201, task2)
    task2_id = (task2 or {}).get("id")

    status, blocked_move, _ = owner.post(
        f"/tasks/{task2_id}/move", {"column_id": in_progress_column["id"], "position": "n"}
    )
    report.expect_status("moving past the WIP limit is rejected", status, 409, blocked_move)
    report.check(
        "rejection names wip_limit_exceeded with the limit",
        blocked_move.get("detail", {}).get("error", {}) == {"code": "wip_limit_exceeded", "limit": 1},
        f"body={blocked_move!r}",
    )

    # --- 4. Checklist, comments, dependencies (US4) ---
    status, item, _ = owner.post(f"/tasks/{task_id}/checklist", {"text": "Write pipeline config"})
    report.expect_status("add checklist item returns 201", status, 201, item)
    item_id = (item or {}).get("id")

    status, item_done, _ = owner.patch(f"/tasks/{task_id}/checklist/{item_id}", {"completed": True})
    report.expect_status("completing checklist item returns 200", status, 200, item_done)
    report.check("checklist item is marked completed", (item_done or {}).get("completed") is True, f"item_done={item_done!r}")

    status, comment, _ = owner.post(f"/tasks/{task_id}/comments", {"body": "Blocked on infra access"})
    report.expect_status("add comment returns 201", status, 201, comment)

    status, dependency, _ = owner.post(f"/tasks/{task_id}/dependencies", {"blocked_task_id": task2_id})
    report.expect_status("declaring a dependency returns 201", status, 201, dependency)

    status, cycle, _ = owner.post(f"/tasks/{task2_id}/dependencies", {"blocked_task_id": task_id})
    report.expect_status("a dependency cycle is rejected", status, 409, cycle)
    report.check("cycle rejection names dependency_cycle", "dependency_cycle" in str(cycle), f"body={cycle!r}")

    status, activity, _ = owner.get(f"/tasks/{task_id}/activity")
    report.expect_status("task activity history returns 200", status, 200, activity)
    types_seen = {e["type"] for e in (activity or {}).get("events", [])}
    report.check(
        "activity merges created/moved/checklist/comment/dependency events",
        {"created", "moved", "checklist", "comment", "dependency"}.issubset(types_seen),
        f"types_seen={types_seen!r}",
    )

    # --- 5. Idea link (US5) ---
    status, idea, _ = owner.post(
        f"/projects/{project_id}/ideas", {"title": "Add dark mode for task link test"}
    )
    report.expect_status("create idea for link test returns 201", status, 201, idea)
    idea_id = (idea or {}).get("id")

    status, linked_task, _ = owner.post(
        f"/boards/{board_id}/tasks",
        {"column_id": todo_column_id, "title": "Implement dark mode", "idea_id": idea_id},
    )
    report.expect_status("creating a task linked to an idea returns 201", status, 201, linked_task)
    report.check(
        "idea_id is set on the created task", (linked_task or {}).get("idea_id") == idea_id, f"linked_task={linked_task!r}"
    )

    other_owner, _o2, _w2, other_project = _bootstrap(suffix, "t7otherowner")
    status, other_idea, _ = other_owner.post(
        f"/projects/{other_project['id']}/ideas", {"title": "Other project idea"}
    )
    other_idea_id = (other_idea or {}).get("id")

    status, cross_link, _ = owner.post(
        f"/boards/{board_id}/tasks",
        {"column_id": todo_column_id, "title": "Bad link", "idea_id": other_idea_id},
    )
    report.expect_status("linking a task to another project's idea is rejected", status, 409, cross_link)
    report.check(
        "cross-project rejection names cross_project_idea_link",
        "cross_project_idea_link" in str(cross_link),
        f"body={cross_link!r}",
    )

    # Not in quickstart.md but cheap to verify while we're here: non-enumeration on tasks.
    outsider = new_verified_user(suffix, "t7outsider")
    status, outsider_read, _ = outsider.get(f"/tasks/{task_id}")
    report.expect_status(
        "an unrelated user gets 404, not 403, reading the task", status, 404, outsider_read
    )

    return report, {}
