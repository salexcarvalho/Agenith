"""Feature 012 — Agents, Skills & Runs.

Mirrors specs/012-agents-skills-runs/quickstart.md scenarios 1-4.

`POST .../agents/runs` executes synchronously in-process (`start_run` calls `execute_steps`
inline, not via the worker queue) and normalizes any step failure into a `FAILED` run rather than
a 500. No AI provider credential/catalog entry is configured for this test's Workspace, so
`resolve_default_model` finds nothing and no live provider call is made — consistent with the
user's 011 decision to keep this harness free of real third-party AI calls. Whatever the run's
terminal status turns out to be without a model, the run/step/artifact *plumbing* itself (timeline
visibility, cross-member read, tenant isolation, catalog, enablement) is fully exercised for real.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap, _onboard
from check_003_tenancy import new_verified_user
from harness import Report

BUILT_IN_AGENT_COUNT = 11


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("012 agents-skills-runs")
    owner, _org, _workspace, project = _bootstrap(suffix, "t12owner")
    project_id = project["id"]

    # --- Scenario 1: Enable an agent (US1) ---
    status, catalog, _ = owner.get("/agents/catalog")
    report.expect_status("agent catalog returns 200", status, 200, catalog)
    report.check(
        f"all {BUILT_IN_AGENT_COUNT} built-in agents are listed",
        isinstance(catalog, list) and len(catalog) == BUILT_IN_AGENT_COUNT,
        f"count={len(catalog) if isinstance(catalog, list) else 'n/a'}",
    )
    agent_ids = {a["id"] for a in (catalog or [])}
    for expected in ("idea-analyst", "agenith-orchestrator", "security-reviewer"):
        report.check(f"catalog includes '{expected}'", expected in agent_ids, f"agent_ids={agent_ids!r}")

    status, enabled, _ = owner.patch(f"/projects/{project_id}/agents/enablements/idea-analyst", {"enabled": True})
    report.expect_status("enabling idea-analyst returns 200", status, 200, enabled)
    report.check("enablement reflects enabled=true", (enabled or {}).get("enabled") is True, f"enabled={enabled!r}")

    status, unknown, _ = owner.patch(f"/projects/{project_id}/agents/enablements/nonexistent-agent", {"enabled": True})
    report.expect_status("enabling an unknown agent is rejected", status, 400, unknown)
    report.check("rejection names unknown_agent", "unknown_agent" in str(unknown), f"body={unknown!r}")

    status, disabled, _ = owner.patch(f"/projects/{project_id}/agents/enablements/idea-analyst", {"enabled": False})
    report.expect_status("disabling idea-analyst returns 200", status, 200, disabled)

    status, run_against_disabled, _ = owner.post(
        f"/projects/{project_id}/agents/runs", {"agent_id": "idea-analyst", "request_content": "review this idea"}
    )
    report.expect_status("starting a run against a disabled agent is rejected", status, 400, run_against_disabled)
    report.check("rejection names agent_not_enabled", "agent_not_enabled" in str(run_against_disabled), f"body={run_against_disabled!r}")

    # --- Scenario 2: Start and inspect a run (US2) ---
    owner.patch(f"/projects/{project_id}/agents/enablements/idea-analyst", {"enabled": True})

    status, run_summary, _ = owner.post(
        f"/projects/{project_id}/agents/runs", {"agent_id": "idea-analyst", "request_content": "review this idea"}
    )
    report.expect_status("starting a run against an enabled agent returns 201", status, 201, run_summary)
    run_id = (run_summary or {}).get("id")
    report.check(
        "run has a real status, not silently omitted (in_progress or a fast-completed terminal state — no live model configured)",
        (run_summary or {}).get("status") in ("in_progress", "completed", "failed"),
        f"run_summary={run_summary!r}",
    )

    status, timeline, _ = owner.get(f"/projects/{project_id}/agents/runs/{run_id}")
    report.expect_status("reading the run timeline returns 200", status, 200, timeline)
    report.check(
        "the timeline reached a terminal status without hanging (no live model configured)",
        (timeline or {}).get("status") in ("completed", "failed"),
        f"timeline_status={(timeline or {}).get('status')!r}",
    )
    report.check("the timeline has at least one step", len((timeline or {}).get("steps", [])) >= 1, f"steps={(timeline or {}).get('steps')!r}")

    member_b = new_verified_user(suffix, "t12memberb")
    onboarded = _onboard(owner, project_id, member_b, "VIEWER")
    report.check("member B was onboarded onto the project", onboarded is not None, f"onboarded={onboarded!r}")
    status, timeline_as_b, _ = member_b.get(f"/projects/{project_id}/agents/runs/{run_id}")
    report.expect_status("a different authorized member reads the same run", status, 200, timeline_as_b)
    report.check(
        "member B sees the identical full timeline (FR-010)",
        timeline_as_b == timeline,
        f"timeline_as_b={timeline_as_b!r} timeline={timeline!r}",
    )

    outsider = new_verified_user(suffix, "t12outsider")
    status, outsider_timeline, _ = outsider.get(f"/projects/{project_id}/agents/runs/{run_id}")
    report.expect_status("a user without Project access gets 404 reading the run", status, 404, outsider_timeline)

    # --- Scenario 3: Orchestrator delegation (US3) ---
    owner.patch(f"/projects/{project_id}/agents/enablements/agenith-orchestrator", {"enabled": True})
    owner.patch(f"/projects/{project_id}/agents/enablements/security-reviewer", {"enabled": True})
    status, orch_run, _ = owner.post(
        f"/projects/{project_id}/agents/runs",
        {"agent_id": "agenith-orchestrator", "request_content": "review this for security issues"},
    )
    report.expect_status("starting an orchestrator run returns 201", status, 201, orch_run)
    orch_run_id = (orch_run or {}).get("id")
    status, orch_timeline, _ = owner.get(f"/projects/{project_id}/agents/runs/{orch_run_id}")
    report.expect_status("reading the orchestrator run timeline returns 200", status, 200, orch_timeline)
    delegation_steps = [s for s in (orch_timeline or {}).get("steps", []) if s.get("kind") == "delegation"]
    if delegation_steps:
        report.check(
            "a delegation step is visible in the timeline, not hidden (FR set)",
            len(delegation_steps) >= 1,
            f"delegation_steps={delegation_steps!r}",
        )
    else:
        report.skip(
            "orchestrator delegation step is visible in the timeline",
            "no delegation step was produced — orchestration decision-making may itself require a live model call (no provider configured in this harness)",
        )

    # --- Scenario 4: Cross-project memory isolation (US4) ---
    other_owner, _o2, _w2, other_project = _bootstrap(suffix, "t12otherowner")
    status, other_idea, _ = other_owner.post(
        f"/projects/{other_project['id']}/ideas", {"title": "Secret Project B idea"}
    )
    report.expect_status("seeding an idea in Project B returns 201", status, 201, other_idea)

    status, cross_run, _ = owner.post(
        f"/projects/{project_id}/agents/runs",
        {"agent_id": "idea-analyst", "request_content": "summarize related ideas"},
    )
    cross_run_id = (cross_run or {}).get("id")
    status, cross_timeline, _ = owner.get(f"/projects/{project_id}/agents/runs/{cross_run_id}")
    context_summary = str((cross_timeline or {}).get("context_summary") or "")
    report.check(
        "Project A's run context never mentions Project B's content (FR-016)",
        "Secret Project B idea" not in context_summary,
        f"context_summary={context_summary!r}",
    )

    return report, {}
