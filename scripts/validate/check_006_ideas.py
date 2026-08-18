"""Feature 006 — Ideas.

Mirrors specs/006-ideas/quickstart.md sections 1-5.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("006 ideas")
    owner, _org, _workspace, project = _bootstrap(suffix, "t6owner")
    project_id = project["id"]

    # --- 1. Create and edit an idea (US1) ---
    status, idea, _ = owner.post(
        f"/projects/{project_id}/ideas",
        {"title": "Add dark mode", "description": "Users want it", "tags": ["ux"]},
    )
    report.expect_status("create idea returns 201", status, 201, idea)
    report.check("a new idea starts in DRAFT", (idea or {}).get("state") == "DRAFT", f"idea={idea!r}")
    idea_id = (idea or {}).get("id")

    status, updated, _ = owner.patch(
        f"/ideas/{idea_id}", {"description": "Users have requested it repeatedly"}
    )
    report.expect_status("editing idea description returns 200", status, 200, updated)
    report.check(
        "description edit is persisted",
        (updated or {}).get("description") == "Users have requested it repeatedly",
        f"updated={updated!r}",
    )

    status, empty_title, _ = owner.post(f"/projects/{project_id}/ideas", {"title": ""})
    report.expect_status("empty title is rejected", status, 422, empty_title)

    # --- 2. Move through the lifecycle (US2) ---
    status, proposed, _ = owner.post(f"/ideas/{idea_id}/transition", {"to_state": "PROPOSED"})
    report.expect_status("DRAFT -> PROPOSED returns 200", status, 200, proposed)
    report.check("state is now PROPOSED", (proposed or {}).get("state") == "PROPOSED", f"proposed={proposed!r}")

    status, skipped, _ = owner.post(f"/ideas/{idea_id}/transition", {"to_state": "APPROVED"})
    report.expect_status("skipping IN_REVIEW is rejected", status, 409, skipped)
    report.check(
        "skip rejection names invalid_transition", "invalid_transition" in str(skipped), f"body={skipped!r}"
    )

    status, in_review, _ = owner.post(f"/ideas/{idea_id}/transition", {"to_state": "IN_REVIEW"})
    report.expect_status("PROPOSED -> IN_REVIEW returns 200", status, 200, in_review)

    status, approved, _ = owner.post(
        f"/ideas/{idea_id}/transition",
        {"to_state": "APPROVED", "rationale": "Clear value, low effort"},
    )
    report.expect_status("IN_REVIEW -> APPROVED (with rationale) returns 200", status, 200, approved)
    report.check("state is now APPROVED", (approved or {}).get("state") == "APPROVED", f"approved={approved!r}")

    # --- 3. Comments and activity history (US3) ---
    status, comment, _ = owner.post(
        f"/ideas/{idea_id}/comments", {"body": "Should this cover the mobile app too?"}
    )
    report.expect_status("add comment returns 201", status, 201, comment)
    comment_id = (comment or {}).get("id")

    status, activity, _ = owner.get(f"/ideas/{idea_id}/activity")
    report.expect_status("activity history returns 200", status, 200, activity)
    events = (activity or {}).get("events", [])
    types_in_order = [e["type"] for e in events]
    report.check(
        "activity is chronological: created, 3 transitions, comment",
        types_in_order == ["created", "transition", "transition", "transition", "comment"],
        f"types={types_in_order!r}",
    )

    status, _, _ = owner.delete(f"/ideas/{idea_id}/comments/{comment_id}")
    report.expect_status("delete comment returns 200", status, 200)

    status, activity_after_delete, _ = owner.get(f"/ideas/{idea_id}/activity")
    report.expect_status("activity history after delete returns 200", status, 200, activity_after_delete)
    comment_events = [e for e in (activity_after_delete or {}).get("events", []) if e["type"] == "comment"]
    report.check(
        "deleted comment stays in the timeline, marked deleted (not removed)",
        len(comment_events) == 1 and comment_events[0]["data"].get("deleted_at") is not None,
        f"comment_events={comment_events!r}",
    )

    # --- 4. Terminal state and concurrency (Edge Cases) ---
    status, archived, _ = owner.post(f"/ideas/{idea_id}/transition", {"to_state": "ARCHIVED"})
    report.expect_status("APPROVED -> ARCHIVED returns 200", status, 200, archived)

    status, past_terminal, _ = owner.post(f"/ideas/{idea_id}/transition", {"to_state": "PLANNED"})
    report.expect_status(
        "transitioning out of a terminal state is rejected", status, 409, past_terminal
    )

    status, comment_on_archived, _ = owner.post(
        f"/ideas/{idea_id}/comments", {"body": "Archiving for now, revisit next quarter"}
    )
    report.expect_status(
        "comments are still allowed on an archived idea", status, 201, comment_on_archived
    )

    # --- 5. Tenant isolation (non-enumeration) ---
    outsider = new_verified_user(suffix, "t6outsider")
    status, outsider_read, _ = outsider.get(f"/ideas/{idea_id}")
    report.expect_status(
        "an unrelated user gets 404, not 403, reading the idea", status, 404, outsider_read
    )

    return report, {}
