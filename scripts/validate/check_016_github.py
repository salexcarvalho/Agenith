"""Feature 016 — GitHub Integration.

Mirrors specs/016-github-integration/quickstart.md scenarios 1-3, restricted to what's reachable
without a live GitHub credential. Unlike 010's AI provider credentials (format-checked only),
`connect_route` calls GitHub for real to validate the token and fetch the account login
(`connect_account` raises `GithubCallFailed`, not a local format check) — there is no way to
establish an active connection without a genuine outbound call to a real third-party API. Per the
user's 011 decision (no real third-party calls from this harness), the entire happy path here —
connect, link a repository, draft, create an issue — is unreachable and declared as a gap. What
remains fully testable is every precondition/access-control check that fires *before* any GitHub
call would happen: non-owner connect rejection, linking without a connection, drafting/creating
without a linked repository, and reads of empty state.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("016 github-integration")
    owner, org, _workspace, project = _bootstrap(suffix, "t16owner")
    org_id, project_id = org["id"], project["id"]

    board = owner.post(f"/projects/{project_id}/boards", {"name": "GitHub Board"})[1]
    todo_column_id = next(c["id"] for c in board["columns"] if c["name"] == "To Do")
    task = owner.post(f"/boards/{board['id']}/tasks", {"column_id": todo_column_id, "title": "Fix the bug"})[1]
    task_id = task["id"]

    # --- Scenario 1: Connection and repository linking (US1) ---
    from check_003_tenancy import new_verified_user
    non_owner = new_verified_user(suffix, "t16nonowner")
    _onboard(owner, project_id, non_owner, "EDITOR")

    status, forbidden, _ = non_owner.post(
        f"/organizations/{org_id}/integrations/github/connection", {"access_token": "ghp_fake_token"}
    )
    report.expect_status("a non-OWNER connecting a GitHub account is rejected", status, 403, forbidden)

    status, no_connection, _ = owner.get(f"/organizations/{org_id}/integrations/github/connection")
    report.expect_status("reading a connection that doesn't exist returns 404", status, 404, no_connection)

    status, link_without_connection, _ = owner.post(
        f"/projects/{project_id}/integrations/github/repositories",
        {"repository_owner": "acme", "repository_name": "widgets"},
    )
    report.expect_status("linking a repository with no active connection is rejected", status, 400, link_without_connection)
    report.check("rejection names no_active_connection", "no_active_connection" in str(link_without_connection), f"body={link_without_connection!r}")

    status, empty_links, _ = owner.get(f"/projects/{project_id}/integrations/github/repositories")
    report.expect_status("listing repository links returns 200", status, 200, empty_links)
    report.check("no repository is linked", empty_links == [], f"empty_links={empty_links!r}")

    # --- Scenario 1 step 3 / Scenario 2 precondition: no repository linked blocks drafting ---
    status, draft_no_repo, _ = owner.post(
        f"/tasks/{task_id}/integrations/github/draft", {"instruction": "draft an issue"}
    )
    report.expect_status("drafting against a Task with no linked repository is rejected", status, 400, draft_no_repo)
    report.check("rejection names no_repository_linked", "no_repository_linked" in str(draft_no_repo), f"body={draft_no_repo!r}")

    # --- Scenario 3 precondition: no repository linked blocks issue creation too ---
    status, issue_no_repo, _ = owner.post(
        f"/tasks/{task_id}/integrations/github/issue", {"title": "Fix the bug", "body": "details"}
    )
    report.expect_status("creating an issue against a Task with no linked repository is rejected", status, 400, issue_no_repo)
    report.check("rejection names no_repository_linked", "no_repository_linked" in str(issue_no_repo), f"body={issue_no_repo!r}")

    status, no_issue, _ = owner.get(f"/tasks/{task_id}/integrations/github/issue")
    report.expect_status("reading issue status with none created returns 404", status, 404, no_issue)

    report.skip(
        "connecting a GitHub account and linking a real repository (Scenario 1 steps 1-2)",
        "connect_account calls GitHub for real to validate the token — no local format-check path exists; "
        "per the user's 011 decision, this harness makes no real third-party API calls",
    )
    report.skip(
        "draft assistance / manual draft submission against a linked repository (Scenario 2)",
        "requires an active connection + linked repository, which requires a real GitHub call to establish",
    )
    report.skip(
        "approval-gated issue creation, duplicate rejection, gateway-failure 502, and reject-path (Scenario 3)",
        "requires an active connection + linked repository, which requires a real GitHub call to establish",
    )

    return report, {}
