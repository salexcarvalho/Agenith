"""Feature 026 — API/front-end parity closeout.

Replays the scenarios from `specs/026-api-frontend-parity-closeout/quickstart.md` that are not
already covered elsewhere in this harness: 6/9/10 live in `check_013_approvals.py` and
`check_014_memory.py`. The headline backend fix of this feature is scenario 7 — cancelling an
approval request you did not initiate must be refused.
"""
from __future__ import annotations

from check_003_tenancy import PASSWORD, new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report, Session


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("026 api-frontend-parity")
    owner, _org, workspace, project = _bootstrap(suffix, "t26owner")
    project_id, workspace_id = project["id"], workspace["id"]
    owner_id = owner.get("/users/me")[1]["id"]

    member = new_verified_user(suffix, "t26member")
    member_id = member.get("/users/me")[1]["id"]
    report.check(
        "second member onboarded",
        _onboard(owner, project_id, member, "EDITOR") is not None,
        "invitation flow did not complete",
    )

    # --- Scenario 1: workspace member role change ---
    status, body, _ = owner.patch(
        f"/workspaces/{workspace_id}/members/{member_id}", {"role": "ADMIN"}
    )
    report.expect_status("workspace member role change returns 200/204", status, (200, 204), body)
    status, members, _ = owner.get(f"/workspaces/{workspace_id}/members")
    entries = members.get("members", members) if isinstance(members, dict) else members
    roles = {m["user_id"]: m["role"] for m in entries} if isinstance(entries, list) else {}
    report.check("the new workspace role is persisted", roles.get(member_id) == "ADMIN", f"roles={roles}")

    # --- Scenarios 2 and 3: idea edit is untracked, transition is tracked ---
    idea = owner.post(f"/projects/{project_id}/ideas", {"title": "Paridade", "content": "conteúdo"})[1]
    idea_id = idea["id"]
    before = owner.get(f"/ideas/{idea_id}/activity")[1]
    before_count = len(before) if isinstance(before, list) else len((before or {}).get("events", []))

    status, edited, _ = owner.patch(f"/ideas/{idea_id}", {"title": "Paridade revisada"})
    report.expect_status("editing an idea returns 200", status, 200, edited)
    report.check(
        "the edit is reflected in the detail view",
        isinstance(edited, dict) and edited.get("title") == "Paridade revisada",
        f"body={edited!r}",
    )
    after_edit = owner.get(f"/ideas/{idea_id}/activity")[1]
    after_edit_count = (
        len(after_edit) if isinstance(after_edit, list) else len((after_edit or {}).get("events", []))
    )
    report.check(
        "an edit adds no activity entry (scenario 2)",
        after_edit_count == before_count,
        f"before={before_count} after={after_edit_count}",
    )

    status, transitioned, _ = owner.post(f"/ideas/{idea_id}/transition", {"to_state": "PROPOSED"})
    report.expect_status("transitioning the idea returns 200", status, 200, transitioned)
    after_transition = owner.get(f"/ideas/{idea_id}/activity")[1]
    events = (
        after_transition
        if isinstance(after_transition, list)
        else (after_transition or {}).get("events", [])
    )
    report.check(
        "the transition IS recorded in activity (scenario 3)",
        any(event.get("type") == "transition" for event in events),
        f"events={[e.get('type') for e in events]}",
    )

    # --- Scenario 4: own idea comment editable/deletable, another user's is not ---
    comment = owner.post(f"/ideas/{idea_id}/comments", {"body": "primeiro"})[1]
    comment_id = comment["id"]
    status, updated, _ = owner.patch(f"/ideas/{idea_id}/comments/{comment_id}", {"body": "editado"})
    report.expect_status("author edits their own idea comment", status, 200, updated)
    report.check(
        "the edited body is returned",
        isinstance(updated, dict) and updated.get("body") == "editado",
        f"body={updated!r}",
    )
    status, denied, _ = member.patch(f"/ideas/{idea_id}/comments/{comment_id}", {"body": "invasão"})
    report.expect_status("another member cannot edit that comment", status, (403, 404), denied)
    status, denied, _ = member.delete(f"/ideas/{idea_id}/comments/{comment_id}")
    report.expect_status("another member cannot delete that comment", status, (403, 404), denied)
    status, _body, _ = owner.delete(f"/ideas/{idea_id}/comments/{comment_id}")
    report.expect_status("the author deletes their own idea comment", status, (200, 204))

    # --- Scenario 5: same rules for task comments ---
    board = owner.post(f"/projects/{project_id}/boards", {"name": "Paridade"})[1]
    column_id = board["columns"][0]["id"]  # a new board ships with the default column set (007)
    task = owner.post(f"/boards/{board['id']}/tasks", {"title": "Tarefa", "column_id": column_id})[1]
    task_comment = owner.post(f"/tasks/{task['id']}/comments", {"body": "primeiro"})[1]
    status, updated, _ = owner.patch(
        f"/tasks/{task['id']}/comments/{task_comment['id']}", {"body": "editado"}
    )
    report.expect_status("author edits their own task comment", status, 200, updated)
    status, denied, _ = member.delete(f"/tasks/{task['id']}/comments/{task_comment['id']}")
    report.expect_status("another member cannot delete that task comment", status, (403, 404), denied)
    status, _body, _ = owner.delete(f"/tasks/{task['id']}/comments/{task_comment['id']}")
    report.expect_status("the author deletes their own task comment", status, (200, 204))

    # --- Scenarios 7 and 8: who may cancel an approval request ---
    owner.put(f"/project/{project_id}/approvals/policy/EXTERNAL_WRITE", {"autonomy_level": "HUMAN_REQUIRED"})
    status, check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "EXTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id,
         "action_context": {"reason": "paridade"}},
    )
    request_id = (check or {}).get("request_id")
    report.check("a HUMAN_REQUIRED check created a pending request", bool(request_id), f"check={check!r}")
    if request_id:
        status, denied, _ = member.post(
            f"/projects/{project_id}/approvals/requests/{request_id}/cancel"
        )
        report.expect_status(
            "a non-initiator cannot cancel the request (scenario 7, the 026 fix)",
            status, 403, denied,
        )
        status, cancelled, _ = owner.post(
            f"/projects/{project_id}/approvals/requests/{request_id}/cancel"
        )
        report.expect_status("the initiator cancels their own request", status, 200, cancelled)
        status, again, _ = owner.post(
            f"/projects/{project_id}/approvals/requests/{request_id}/cancel"
        )
        report.expect_status("cancelling a resolved request is refused (scenario 8)", status, 409, again)

    # --- Scenario 11: AI usage report answers even with no usage yet ---
    status, usage, _ = owner.get(f"/projects/{project_id}/ai/usage")
    report.expect_status("project AI usage report returns 200", status, 200, usage)
    report.check(
        "the zero-state answers with an empty record set rather than an error",
        isinstance(usage, dict) and isinstance(usage.get("records"), list),
        f"usage={str(usage)[:200]}",
    )

    # --- Scenario 12: sign out everywhere ---
    # A second device for the same account: a fresh cookie jar signing in again, not a new user.
    second_device = Session("t26member-device2")
    status, body, _ = second_device.post(
        "/auth/login", {"email": f"t26member-{suffix}@example.com", "password": PASSWORD}
    )
    report.expect_status("the same account signs in from a second device", status, 200, body)
    status, sessions, _ = member.get("/auth/sessions")
    report.expect_status("session list returns 200", status, 200, sessions)
    status, body, _ = member.post("/auth/logout-all")
    report.expect_status("sign out everywhere returns 200/204", status, (200, 204), body)
    status, body, _ = member.get("/users/me")
    report.expect_status("the calling session is terminated", status, 401, body)
    status, body, _ = second_device.get("/users/me")
    report.expect_status("the other device's session is terminated too", status, 401, body)

    return report, {}
