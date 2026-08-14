# Quickstart: Agents, Skills & Runs

## Prerequisites

- 006/011 design artifacts available. A Project with an authorized member, and a Workspace with at
  least one enabled model in its effective catalog (010/011).

## Validation Scenario 1 — Enable an agent (User Story 1)

1. `GET /api/agents/catalog` — expect all 11 built-in agents listed.
2. As an authorized member, `PATCH /api/projects/{project_id}/agents/enablements/idea-analyst` with
   `{ "enabled": true }` — expect 200.
3. Attempt `PATCH .../enablements/nonexistent-agent` — expect 400 `unknown_agent` (FR-002).
4. `PATCH` with `{ "enabled": false }` — expect 200; a subsequent run-start attempt against it
   fails (Scenario 2 step 3).

## Validation Scenario 2 — Start and inspect a run (User Story 2)

1. Re-enable `idea-analyst` (Scenario 1).
2. `POST /api/projects/{project_id}/agents/runs` with `{ "agent_id": "idea-analyst", "request_content":
   "review this idea" }` — expect 201, `status: in_progress`.
3. Attempt a run against a disabled agent — expect 400 `agent_not_enabled` (FR-004).
4. `GET /api/projects/{project_id}/agents/runs/{run_id}` — expect steps/artifacts populate as
   execution proceeds, eventually `status: completed`.
5. As a different authorized Project member (not the original requester), repeat step 4 — expect
   the same full timeline visible (FR-010).
6. As a user without Project access, repeat step 4 — expect 404.

## Validation Scenario 3 — Orchestrator delegation (User Story 3)

1. Enable both `agenith-orchestrator` and `security-reviewer`.
2. Start a run against the Orchestrator with a security-flavored request.
3. `GET` the run — expect a `Step` with `kind: delegation` referencing the Security Reviewer,
   visible in the timeline (not hidden).
4. Disable `security-reviewer`, repeat step 2 — expect the Orchestrator's delegation option for it
   unavailable (FR-013).

## Validation Scenario 4 — Cross-project memory isolation (User Story 4)

1. Start a run in Project A referencing content that exists only in Project B.
2. `GET` the run's timeline — expect the context summary shows no Project B content (FR-016).

## Expected Outcome

All scenarios pass with zero write operations against any Idea/Task/Board/other-module entity
performed anywhere in the `agents` module's code (FR-014) — verified structurally, not just
behaviorally, per plan.md's Testing Strategy item 1.
