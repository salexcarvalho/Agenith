"""Feature 015 — SpecKit Product Integration.

Mirrors specs/015-speckit-product-integration/quickstart.md scenarios 1-4. `draft-assistance`
internally starts a hidden agent run (012) that must COMPLETE with a real artifact to produce a
suggestion — FR-006 explicitly requires "unavailable" (200) rather than a fabricated suggestion
when that GENERATE step can't run for real, which is exactly this harness's situation (no live AI
provider configured). Scenario 2's accept/decline sub-flow is skipped as a declared gap; the
"unavailable" contract itself is verified for real.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap, _onboard
from check_003_tenancy import new_verified_user
from harness import Report


def _approve_idea(owner, project_id: str, title: str) -> str:
    idea = owner.post(f"/projects/{project_id}/ideas", {"title": title})[1]
    idea_id = idea["id"]
    owner.post(f"/ideas/{idea_id}/transition", {"to_state": "PROPOSED"})
    owner.post(f"/ideas/{idea_id}/transition", {"to_state": "IN_REVIEW"})
    owner.post(f"/ideas/{idea_id}/transition", {"to_state": "APPROVED", "rationale": "ready for speckit"})
    return idea_id


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("015 speckit-product-integration")
    owner, _org, _workspace, project = _bootstrap(suffix, "t15owner")
    project_id = project["id"]

    approved_idea_id = _approve_idea(owner, project_id, "Add dark mode")
    draft_idea = owner.post(f"/projects/{project_id}/ideas", {"title": "Half-baked idea"})[1]
    draft_idea_id = draft_idea["id"]

    board = owner.post(f"/projects/{project_id}/boards", {"name": "SpecKit Board"})[1]
    todo_column_id = next(c["id"] for c in board["columns"] if c["name"] == "To Do")
    task = owner.post(f"/boards/{board['id']}/tasks", {"column_id": todo_column_id, "title": "Implement dark mode"})[1]
    task_id = task["id"]

    approver = new_verified_user(suffix, "t15approver")
    _onboard(owner, project_id, approver, "EDITOR")
    approver_id = approver.get("/users/me")[1]["id"]
    owner.patch(f"/projects/{project_id}/members/{approver_id}", {"approver": True})

    # --- Scenario 1: Context assembly with approved-only content (US1) ---
    status, mixed, _ = owner.post(
        f"/projects/{project_id}/speckit/contexts", {"idea_ids": [approved_idea_id, draft_idea_id], "task_ids": []}
    )
    if status == 400:
        report.check("a mix of APPROVED and DRAFT ideas is rejected (reject variant)", "content_not_approved" in str(mixed), f"body={mixed!r}")
    elif status == 201:
        report.check("a mix of APPROVED and DRAFT ideas silently filters to only APPROVED content (filter variant)", approved_idea_id in mixed.get("content_snapshot", ""), f"mixed={mixed!r}")
    else:
        report.check(f"submitting mixed-state ideas returns 400 or 201, got {status}", False, f"body={mixed!r}")

    status, context, _ = owner.post(
        f"/projects/{project_id}/speckit/contexts", {"idea_ids": [approved_idea_id], "task_ids": [task_id]}
    )
    report.expect_status("building a context from only APPROVED content returns 201", status, 201, context)
    context_id = (context or {}).get("id")
    original_snapshot = (context or {}).get("content_snapshot")

    owner.patch(f"/ideas/{approved_idea_id}", {"description": "Changed after the context snapshot was taken"})
    status, refetched, _ = owner.get(f"/projects/{project_id}/speckit/contexts/{context_id}")
    report.expect_status("re-fetching the context returns 200", status, 200, refetched)
    report.check(
        "the context snapshot is immutable — editing the source idea afterward doesn't change it (FR-003)",
        (refetched or {}).get("content_snapshot") == original_snapshot,
        f"refetched={refetched!r}",
    )

    # --- Scenario 2: Draft assistance (US2) ---
    status, assistance, _ = owner.post(
        f"/projects/{project_id}/speckit/contexts/{context_id}/draft-assistance",
        {"instruction": "tighten the language"},
    )
    report.expect_status("requesting draft assistance returns 200 or 201", status, (200, 201), assistance)
    if (assistance or {}).get("status") == "unavailable":
        report.check(
            "no live AI provider configured — draft assistance degrades to 'unavailable', not a fabricated suggestion (FR-006)",
            status == 200,
            f"assistance={assistance!r}",
        )
        report.skip(
            "accepting/declining a real draft suggestion changes the context content (Scenario 2 steps 2-3)",
            "no suggestion was produced — draft-assistance requires a live AI provider round-trip in this harness",
        )
    else:
        report.skip(
            "accept/decline draft suggestion flow",
            f"draft-assistance unexpectedly produced a real suggestion in this no-credential harness: {assistance!r}",
        )

    # --- Scenario 3: Export approval gate (US3) ---
    status, export_pending, _ = owner.post(f"/projects/{project_id}/speckit/contexts/{context_id}/export")
    report.expect_status("requesting export returns 202 pending approval", status, 202, export_pending)
    report.check(
        "export is pending approval with a request id (013's HUMAN_REQUIRED default)",
        (export_pending or {}).get("status") == "pending_approval" and (export_pending or {}).get("approval_request_id"),
        f"export_pending={export_pending!r}",
    )
    approval_request_id = (export_pending or {}).get("approval_request_id")

    status, decision, _ = approver.post(
        f"/projects/{project_id}/approvals/requests/{approval_request_id}/decisions",
        {"decision": "approve", "rationale": "ready"},
    )
    report.expect_status("the eligible approver approving the export request returns 201", status, 201, decision)

    status, finalized, _ = owner.get(f"/projects/{project_id}/speckit/contexts/{context_id}")
    report.expect_status("re-fetching the context after approval returns 200", status, 200, finalized)

    status, exports, _ = owner.get(f"/projects/{project_id}/speckit/exports")
    report.expect_status("listing exports returns 200", status, 200, exports)
    finalized_export = next((e for e in (exports or []) if e.get("approval_request_id") == approval_request_id), None)
    report.check("the finalized export is listed, referencing the approval request", finalized_export is not None, f"exports={exports!r}")
    export_id = (finalized_export or {}).get("id")

    # Reject variant: a second context, exported and rejected — no export should appear.
    context2 = owner.post(f"/projects/{project_id}/speckit/contexts", {"idea_ids": [approved_idea_id], "task_ids": []})[1]
    export_count_before_reject = len(exports or [])
    status, export2_pending, _ = owner.post(f"/projects/{project_id}/speckit/contexts/{context2['id']}/export")
    approval_request_id_2 = (export2_pending or {}).get("approval_request_id")
    status, reject_decision, _ = approver.post(
        f"/projects/{project_id}/approvals/requests/{approval_request_id_2}/decisions",
        {"decision": "reject", "rationale": "not ready"},
    )
    report.expect_status("the eligible approver rejecting the export request returns 201", status, 201, reject_decision)
    owner.get(f"/projects/{project_id}/speckit/contexts/{context2['id']}")  # triggers finalize_export_if_approved (no-op on reject)
    status, exports_after_reject, _ = owner.get(f"/projects/{project_id}/speckit/exports")
    report.check(
        "rejecting the approval produces no export — the listing count is unchanged",
        len(exports_after_reject or []) == export_count_before_reject,
        f"before={export_count_before_reject} after={len(exports_after_reject or [])}",
    )

    # --- Scenario 4: Version history immutability (US4) ---
    context3 = owner.post(f"/projects/{project_id}/speckit/contexts", {"idea_ids": [approved_idea_id], "task_ids": [task_id]})[1]
    status, export3_pending, _ = owner.post(f"/projects/{project_id}/speckit/contexts/{context3['id']}/export")
    approval_request_id_3 = (export3_pending or {}).get("approval_request_id")
    approver.post(
        f"/projects/{project_id}/approvals/requests/{approval_request_id_3}/decisions",
        {"decision": "approve", "rationale": "second export"},
    )
    owner.get(f"/projects/{project_id}/speckit/contexts/{context3['id']}")
    exports_final = owner.get(f"/projects/{project_id}/speckit/exports")[1]
    export2_id = next((e["id"] for e in (exports_final or []) if e.get("approval_request_id") == approval_request_id_3), None)

    status, detail_a, _ = owner.get(f"/projects/{project_id}/speckit/exports/{export_id}")
    status, detail_b, _ = owner.get(f"/projects/{project_id}/speckit/exports/{export2_id}")
    report.check(
        "two distinct exports have distinct version_label/content",
        detail_a and detail_b and detail_a["version_label"] != detail_b["version_label"] and detail_a["export_content"] != detail_b["export_content"],
        f"detail_a={detail_a!r} detail_b={detail_b!r}",
    )

    status, reread_a, _ = owner.get(f"/projects/{project_id}/speckit/exports/{export_id}")
    report.check(
        "re-reading the same export returns byte-identical content across repeated calls",
        reread_a == detail_a,
        f"reread_a={reread_a!r} detail_a={detail_a!r}",
    )

    return report, {}
