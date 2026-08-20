"""Feature 032 — Batch GitHub issues + branch suggestion.

Mirrors specs/032-batch-github-issues/quickstart.md, restricted to what's reachable without a
live GitHub credential (same live/stubbed split as check_016: establishing a connection requires
a genuine outbound GitHub call, so every batch happy path is a documented gap; integration tests
cover them via MockTransport). Fully testable live: batch validation guards that fire before any
GitHub call (empty selection, unknown task, no repository linked), the RBAC shield, and US2's
branch_suggestion field, which is computed locally with no external dependency.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("032 batch-github-issues")
    owner, org, _workspace, project = _bootstrap(suffix, "t32owner")
    project_id = project["id"]

    board = owner.post(f"/projects/{project_id}/boards", {"name": "Batch Board"})[1]
    todo_column_id = next(c["id"] for c in board["columns"] if c["name"] == "To Do")
    task = owner.post(
        f"/boards/{board['id']}/tasks", {"column_id": todo_column_id, "title": "Exportar relatório CSV"}
    )[1]
    task_id = task["id"]

    # --- US2: branch suggestion is deterministic, local, and always present ---
    status, detail, _ = owner.get(f"/tasks/{task_id}")
    report.expect_status("task detail returns 200", status, 200, detail)
    ref = task_id.replace("-", "")[:8]
    report.check(
        "branch_suggestion is feature/<ref8>-<slug> from the task id + title",
        detail.get("branch_suggestion") == f"feature/{ref}-exportar-relatorio-csv",
        f"branch_suggestion={detail.get('branch_suggestion')!r}",
    )

    # --- US1 guards that fire before any GitHub call ---
    status, empty, _ = owner.post(f"/projects/{project_id}/github/issue-batches", {"task_ids": []})
    report.expect_status("an empty batch selection is rejected at the schema boundary", status, 422, empty)

    status, no_repo, _ = owner.post(
        f"/projects/{project_id}/github/issue-batches", {"task_ids": [task_id]}
    )
    report.expect_status("a batch with no repository linked is rejected", status, 409, no_repo)
    report.check("rejection names no_repository_linked", "no_repository_linked" in str(no_repo), f"body={no_repo!r}")

    ghost = "00000000-0000-0000-0000-000000000032"
    status, unknown, _ = owner.post(
        f"/projects/{project_id}/github/issue-batches", {"task_ids": [ghost]}
    )
    report.expect_status("a batch referencing an unknown task returns 404", status, 404, unknown)

    # --- RBAC: VIEWER cannot submit batches ---
    viewer = new_verified_user(suffix, "t32viewer")
    _onboard(owner, project_id, viewer, "VIEWER")
    status, forbidden, _ = viewer.post(
        f"/projects/{project_id}/github/issue-batches", {"task_ids": [task_id]}
    )
    report.expect_status("a VIEWER submitting a batch is rejected", status, 403, forbidden)

    report.skip(
        "batch happy path (one approval check, one issue per task, traceability footer) and "
        "blocked-then-approved re-drive with zero GitHub calls while blocked",
        "requires an active connection + linked repository, which requires a real GitHub call to "
        "establish; covered by apps/api/tests/integrations/github/test_issue_batch.py via MockTransport",
    )

    return report, {}
