"""Feature 030 — Idea Specification.

Live coverage mirrors 029's discipline: cost-free guards, provider boundary (dead key →
failed run, no partial draft), immutability/state guards and RBAC run against the real
stack; the AI happy path needs a real provider key and is covered by 15 stubbed-transport
integration tests (tests/ideas/test_specification_*.py).
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("030 idea-specification")
    owner, org, _workspace, project = _bootstrap(suffix, "t30owner")
    project_id = project["id"]

    status, idea, _ = owner.post(f"/projects/{project_id}/ideas", {"title": "Especificar isto"})
    idea_id = (idea or {}).get("id")

    # --- Guard: idea must be APPROVED, with the state echoed back (FR-001) ---
    status, body, _ = owner.post(f"/projects/{project_id}/ideas/{idea_id}/specifications")
    report.expect_status("a DRAFT idea is rejected", status, 409, body)
    report.check("rejection names idea_not_approved + state", "idea_not_approved" in str(body) and "DRAFT" in str(body), f"body={body!r}")

    for state in ("PROPOSED", "IN_REVIEW", "APPROVED"):
        owner.post(f"/ideas/{idea_id}/transition", {"to_state": state})

    # --- Guard: no enabled model (FR mirror of 029) ---
    status, body, _ = owner.post(f"/projects/{project_id}/ideas/{idea_id}/specifications")
    report.expect_status("no enabled model is rejected", status, 422, body)
    status, runs, _ = owner.get(f"/projects/{project_id}/agents/runs")
    report.check("no run was created by rejected drafts", runs == [], f"runs={runs!r}")

    # --- Provider boundary: dead key → failed run, no draft offered ---
    owner.post(f"/organizations/{org['id']}/ai/providers/openai/credential", {"api_key": "sk-" + "b" * 40})
    status, entry, _ = owner.post(
        f"/organizations/{org['id']}/ai/catalog",
        {"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}},
    )
    owner.patch(f"/organizations/{org['id']}/ai/catalog/{(entry or {}).get('id')}", {"enabled": True})

    status, body, _ = owner.post(f"/projects/{project_id}/ideas/{idea_id}/specifications")
    report.expect_status("a dead provider fails the draft at the gateway boundary", status, 502, body)
    status, current, _ = owner.get(f"/projects/{project_id}/ideas/{idea_id}/specifications/current")
    report.expect_status("no current specification exists after the failure", status, 404, current)
    status, versions, _ = owner.get(f"/projects/{project_id}/ideas/{idea_id}/specifications")
    report.check(
        "the failed attempt is a readable failed version",
        isinstance(versions, list) and len(versions) == 1 and versions[0].get("status") == "failed",
        f"versions={versions!r}",
    )
    status, runs, _ = owner.get(f"/projects/{project_id}/agents/runs")
    report.check(
        "the failed attempt is a traceable failed run",
        isinstance(runs, list) and len(runs) == 1 and runs[0].get("status") == "failed",
        f"runs={runs!r}",
    )

    # --- Immutability guard is reachable (409 on a non-draft) ---
    failed_id = versions[0]["id"] if isinstance(versions, list) and versions else None
    status, body, _ = owner.patch(
        f"/projects/{project_id}/ideas/{idea_id}/specifications/{failed_id}/sections/risks",
        {"content": "tentativa"},
    )
    report.check("a non-draft version rejects edits", status == 409, f"status={status} body={body!r}")

    # --- RBAC ---
    viewer = new_verified_user(suffix, "t30viewer")
    _onboard(owner, project_id, viewer, "VIEWER")
    status, body, _ = viewer.get(f"/projects/{project_id}/ideas/{idea_id}/specifications")
    report.expect_status("a VIEWER can read versions", status, 200, body)
    status, body, _ = viewer.post(f"/projects/{project_id}/ideas/{idea_id}/specifications")
    report.check("a VIEWER cannot draft", status in (403, 404), f"status={status}")

    report.skip(
        "AI happy path (draft → edit → approve → PLANNED → versions) against a live provider",
        "requires a real provider key; covered by 15 stubbed-transport integration tests "
        "(test_specification_draft/approve/versions/authz.py)",
    )
    return report, {}
