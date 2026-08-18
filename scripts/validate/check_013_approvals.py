"""Feature 013 — Approval Engine.

Mirrors specs/013-approval-engine/quickstart.md scenarios 1-4. The project creator is
PROJECT_MANAGER (`create_project.py`), used throughout as the authorized administrator/approver.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap, _onboard
from check_003_tenancy import new_verified_user
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("013 approval-engine")
    owner, _org, _workspace, project = _bootstrap(suffix, "t13owner")
    project_id = project["id"]
    owner_id = owner.get("/users/me")[1]["id"]

    # --- Scenario 1: Policy configuration and floor enforcement (US1) ---
    status, policy, _ = owner.put(
        f"/project/{project_id}/approvals/policy/INTERNAL_WRITE", {"autonomy_level": "SUPERVISED"}
    )
    report.expect_status("setting INTERNAL_WRITE to SUPERVISED returns 200", status, 200, policy)

    status, floor_violation, _ = owner.put(
        f"/project/{project_id}/approvals/policy/DESTRUCTIVE", {"autonomy_level": "AUTO"}
    )
    report.expect_status("setting DESTRUCTIVE to AUTO (below its floor) is rejected", status, 400, floor_violation)
    report.check("rejection names policy_floor_violation", "policy_floor_violation" in str(floor_violation), f"body={floor_violation!r}")

    status, policies, _ = owner.get(f"/project/{project_id}/approvals/policy")
    report.expect_status("listing policy returns 200", status, 200, policies)
    external_write = next((p for p in (policies or []) if p["risk_class"] == "EXTERNAL_WRITE"), None)
    report.check(
        "a never-configured risk class defaults to HUMAN_REQUIRED, marked as a default (FR-004)",
        external_write is not None and external_write["is_default"] is True and external_write["autonomy_level"] == "HUMAN_REQUIRED",
        f"external_write={external_write!r}",
    )

    # --- Scenario 2: Policy-check outcomes (US2) ---
    status, generate_check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "GENERATE", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    report.expect_status("checking a default-AUTO risk class returns 200", status, 200, generate_check)
    report.check(
        "GENERATE (default AUTO) proceeds with no request created",
        (generate_check or {}).get("outcome") == "proceed" and (generate_check or {}).get("request_id") is None,
        f"generate_check={generate_check!r}",
    )

    status, internal_write_check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "INTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    report.check(
        "INTERNAL_WRITE (SUPERVISED from Scenario 1) proceeds with a log",
        (internal_write_check or {}).get("outcome") == "proceed_with_log",
        f"internal_write_check={internal_write_check!r}",
    )

    status, external_write_check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "EXTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    report.check(
        "EXTERNAL_WRITE (default HUMAN_REQUIRED) blocks pending approval, with a request_id",
        (external_write_check or {}).get("outcome") == "blocked_pending_approval"
        and (external_write_check or {}).get("request_id") is not None,
        f"external_write_check={external_write_check!r}",
    )
    pending_request_id = (external_write_check or {}).get("request_id")

    # quickstart.md's step 4 reads "Configure READ_ONLY for a risk class" — but READ_ONLY is an
    # AutonomyLevel (a hard ceiling: no ApprovalRequest, no approval workflow at all), not a
    # RiskClass; confirmed against apps/api/src/agenith/approvals/domain/entities.py. The doc's
    # wording conflated the two. Fixed to configure a risk class's autonomy_level to READ_ONLY.
    owner.put(f"/project/{project_id}/approvals/policy/GENERATE", {"autonomy_level": "READ_ONLY"})
    status, read_only_check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "GENERATE", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    report.check(
        "a risk class configured READ_ONLY blocks unconditionally, no request created",
        (read_only_check or {}).get("outcome") == "blocked_unconditionally" and (read_only_check or {}).get("request_id") is None,
        f"read_only_check={read_only_check!r}",
    )

    # Separately: the quickstart's confusion surfaced a real robustness gap — an actually
    # unrecognized risk_class value crashed with a bare 500 instead of a handled 400. Fixed in
    # apps/api/src/agenith/approvals/api/router.py's check_policy_route.
    status, bad_risk_class, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "NOT_A_REAL_RISK_CLASS", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    report.expect_status("an unrecognized risk_class is a clean 400, not a raw 500", status, 400, bad_risk_class)
    report.check("rejection names invalid_risk_class", "invalid_risk_class" in str(bad_risk_class), f"body={bad_risk_class!r}")

    # --- Scenario 3: Approval decision lifecycle (US3) ---
    # A different member decides — self-approval by the initiating actor is tested separately below.
    approver = new_verified_user(suffix, "t13approver")
    onboarded = _onboard(owner, project_id, approver, "EDITOR")
    report.check("the approver was onboarded onto the project", onboarded is not None, f"onboarded={onboarded!r}")
    approver_id = approver.get("/users/me")[1]["id"]
    status, flagged, _ = owner.patch(f"/projects/{project_id}/members/{approver_id}", {"approver": True})
    report.expect_status("granting ProjectMembership.approver=true returns 200", status, 200, flagged)

    status, decided, _ = approver.post(
        f"/projects/{project_id}/approvals/requests/{pending_request_id}/decisions",
        {"decision": "approve", "rationale": "reviewed, looks fine"},
    )
    report.expect_status("deciding the pending request returns 201", status, 201, decided)

    status, request_detail, _ = owner.get(f"/projects/{project_id}/approvals/requests/{pending_request_id}")
    report.check("the request status is now approved", (request_detail or {}).get("status") == "approved", f"request_detail={request_detail!r}")

    status, redecide, _ = approver.post(
        f"/projects/{project_id}/approvals/requests/{pending_request_id}/decisions",
        {"decision": "approve", "rationale": "trying again"},
    )
    report.expect_status("deciding an already-decided request is rejected", status, 403, redecide)
    report.check("rejection names request_not_pending", "request_not_pending" in str(redecide), f"body={redecide!r}")

    status, self_check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "EXTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    self_request_id = (self_check or {}).get("request_id")
    status, self_approve, _ = owner.post(
        f"/projects/{project_id}/approvals/requests/{self_request_id}/decisions",
        {"decision": "approve", "rationale": "approving my own request"},
    )
    report.expect_status("the initiating actor deciding their own request is rejected", status, 403, self_approve)
    report.check("rejection names self_approval_rejected", "self_approval_rejected" in str(self_approve), f"body={self_approve!r}")

    plain_member = new_verified_user(suffix, "t13plainmember")
    _onboard(owner, project_id, plain_member, "VIEWER")
    status, non_approver_check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "EXTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    another_request_id = (non_approver_check or {}).get("request_id")
    status, non_approver_decide, _ = plain_member.post(
        f"/projects/{project_id}/approvals/requests/{another_request_id}/decisions",
        {"decision": "approve", "rationale": "not eligible"},
    )
    report.expect_status(
        "a member with no PROJECT_MANAGER/approver standing deciding is rejected", status, 403, non_approver_decide
    )

    # --- Scenario 4: Cancellation hook (Edge Cases) ---
    status, cancel_check, _ = owner.post(
        "/internal/approvals/check",
        {"risk_class": "EXTERNAL_WRITE", "project_id": project_id, "actor_id": owner_id, "action_context": {}},
    )
    cancel_request_id = (cancel_check or {}).get("request_id")
    status, cancelled, _ = owner.post(f"/projects/{project_id}/approvals/requests/{cancel_request_id}/cancel")
    report.expect_status("cancelling a pending request returns 200", status, 200, cancelled)
    report.check("cancelled request status is cancelled", (cancelled or {}).get("status") == "cancelled", f"cancelled={cancelled!r}")

    status, decide_cancelled, _ = approver.post(
        f"/projects/{project_id}/approvals/requests/{cancel_request_id}/decisions",
        {"decision": "approve", "rationale": "too late"},
    )
    report.expect_status("deciding a cancelled request is rejected", status, 403, decide_cancelled)
    report.check("rejection names request_not_pending", "request_not_pending" in str(decide_cancelled), f"body={decide_cancelled!r}")

    return report, {}
