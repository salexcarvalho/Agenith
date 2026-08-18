"""Feature 014 — Project Memory.

Mirrors specs/014-project-memory/quickstart.md scenarios 1-3. Project A and B both live in the
same Workspace (per the quickstart's own prerequisites), under one Organization — the owner is
already OrganizationRole.OWNER, which `create_grant`'s dual-scope-authority check accepts on its
own (no explicit WorkspaceMembership needed, unlike 010's workspace-scoped AI endpoints).
"""
from __future__ import annotations

from check_004_rbac import _bootstrap, _onboard
from check_003_tenancy import new_verified_user
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("014 project-memory")
    owner, _org, workspace, project_a = _bootstrap(suffix, "t14owner")
    project_a_id = project_a["id"]

    status, project_b, _ = owner.post(
        "/projects", {"workspace_id": workspace["id"], "name": "Memory Project B", "visibility": "PRIVATE"}
    )
    report.expect_status("create Project B in the same Workspace returns 201", status, 201, project_b)
    project_b_id = (project_b or {}).get("id")

    # --- Scenario 1: Provenance and default isolation (US1-2) ---
    owner.patch(f"/projects/{project_a_id}/agents/enablements/idea-analyst", {"enabled": True})
    status, run_summary, _ = owner.post(
        f"/projects/{project_a_id}/agents/runs", {"agent_id": "idea-analyst", "request_content": "review this idea"}
    )
    report.expect_status("starting the seeding run in Project A returns 201", status, 201, run_summary)

    status, records, _ = owner.get(f"/projects/{project_a_id}/memory")
    report.expect_status("project A memory listing returns 200", status, 200, records)
    if not records:
        report.skip(
            "a completed run creates a MemoryRecord with full provenance (Scenario 1 step 1-2)",
            "the seeding run did not reach COMPLETED (record_memory only fires on RunStatus.COMPLETED, "
            "and no live AI provider is configured in this harness) — no record to inspect",
        )
    else:
        record = records[0]
        report.check(
            "the record carries source_run_id/source_agent_id/created_at provenance (FR-002)",
            all(record.get(k) for k in ("source_run_id", "source_agent_id", "created_at")),
            f"record={record!r}",
        )

    status, cross_before_grant, _ = owner.get(f"/projects/{project_b_id}/memory/from/{project_a_id}")
    report.expect_status("cross-project read with no grant returns 200 (not an error)", status, 200, cross_before_grant)
    report.check("cross-project read with no grant returns an empty list (FR-005)", cross_before_grant == [], f"cross_before_grant={cross_before_grant!r}")

    # --- Scenario 2: Grant lifecycle (US3) ---
    non_admin = new_verified_user(suffix, "t14nonadmin")
    _onboard(owner, project_a_id, non_admin, "EDITOR")
    status, denied_grant, _ = non_admin.post(
        "/memory/grants",
        {"source_project_id": project_a_id, "target_project_id": project_b_id, "reason": "shared planning context"},
    )
    report.expect_status("a non-administrator creating a grant is rejected", status, 403, denied_grant)
    report.check("rejection names grant_authority_denied", "grant_authority_denied" in str(denied_grant), f"body={denied_grant!r}")

    status, grant, _ = owner.post(
        "/memory/grants",
        {"source_project_id": project_a_id, "target_project_id": project_b_id, "reason": "shared planning context"},
    )
    report.expect_status("the dual-scope administrator creating a grant returns 201", status, 201, grant)
    grant_id = (grant or {}).get("id")

    status, cross_after_grant, _ = owner.get(f"/projects/{project_b_id}/memory/from/{project_a_id}")
    report.expect_status("cross-project read after a grant returns 200", status, 200, cross_after_grant)
    if records:
        report.check(
            "Project A's record is now visible cross-project once granted",
            len(cross_after_grant or []) == len(records),
            f"cross_after_grant={cross_after_grant!r}",
        )

    status, _, _ = owner.delete(f"/memory/grants/{grant_id}")
    report.expect_status("revoking the grant returns 204", status, 204)

    status, cross_after_revoke, _ = owner.get(f"/projects/{project_b_id}/memory/from/{project_a_id}")
    report.check(
        "cross-project read is empty again immediately after revoke, no grace period (FR-008)",
        cross_after_revoke == [],
        f"cross_after_revoke={cross_after_revoke!r}",
    )

    # --- Scenario 3: Retention and deletion (US4) ---
    status, re_grant, _ = owner.post(
        "/memory/grants",
        {"source_project_id": project_a_id, "target_project_id": project_b_id, "reason": "shared planning context (re-grant)"},
    )
    report.expect_status("re-granting returns 201", status, 201, re_grant)

    status, retention, _ = owner.put(f"/projects/{project_a_id}/memory/retention-policy", {"window_days": 0})
    report.expect_status("setting a 0-day retention window returns 200", status, 200, retention)

    status, records_after_retention, _ = owner.get(f"/projects/{project_a_id}/memory")
    report.expect_status("project A memory listing after retention change returns 200", status, 200, records_after_retention)
    if records:
        report.check(
            "the earlier record is now excluded by the 0-day retention window (FR-011)",
            records_after_retention == [],
            f"records_after_retention={records_after_retention!r}",
        )

    status, cross_after_retention, _ = owner.get(f"/projects/{project_b_id}/memory/from/{project_a_id}")
    if records:
        report.check(
            "retention applies uniformly to the cross-project read path too (FR-011)",
            cross_after_retention == [],
            f"cross_after_retention={cross_after_retention!r}",
        )

    owner.put(f"/projects/{project_a_id}/memory/retention-policy", {"window_days": None})
    status, run2, _ = owner.post(
        f"/projects/{project_a_id}/agents/runs", {"agent_id": "idea-analyst", "request_content": "review this idea again"}
    )
    status, fresh_records, _ = owner.get(f"/projects/{project_a_id}/memory")
    if fresh_records:
        new_record_id = fresh_records[0]["id"]
        status, _, _ = owner.delete(f"/projects/{project_a_id}/memory/{new_record_id}")
        report.expect_status("explicitly deleting a memory record returns 204", status, 204)
        status, records_after_delete, _ = owner.get(f"/projects/{project_a_id}/memory")
        report.check(
            "the deleted record is immediately excluded from subsequent reads (FR-012)",
            all(r["id"] != new_record_id for r in (records_after_delete or [])),
            f"records_after_delete={records_after_delete!r}",
        )
    else:
        report.skip(
            "explicit deletion immediately excludes the record from subsequent reads (Scenario 3 step 4)",
            "no fresh MemoryRecord was produced to delete (no live AI provider configured in this harness)",
        )

    return report, {}
