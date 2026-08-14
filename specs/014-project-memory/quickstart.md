# Quickstart: Project Memory

## Prerequisites

- 012's design artifacts available. Two Projects (A, B) in the same Workspace, with an
  Organization/Workspace-level administrator having governing access to both.

## Validation Scenario 1 — Provenance and default isolation (User Stories 1-2)

1. Trigger an agent run (012) in Project A that produces memory content — confirm a `MemoryRecord`
   is created with `source_run_id`/`source_agent_id`/`created_at` populated.
2. `GET /api/projects/{project_a_id}/memory` — expect the record with full provenance visible
   (FR-002).
3. `GET /api/projects/{project_b_id}/memory/from/{project_a_id}` (no grant yet) — expect `[]`, not
   an error (FR-005).

## Validation Scenario 2 — Grant lifecycle (User Story 3)

1. As the dual-scope administrator, `POST /api/memory/grants` with `{ "source_project_id":
   project_a_id, "target_project_id": project_b_id, "reason": "shared planning context" }` —
   expect 201.
2. `GET /api/projects/{project_b_id}/memory/from/{project_a_id}` — expect Project A's record now
   returned, and a `MemoryAccessLog` entry created (FR-007).
3. `DELETE /api/memory/grants/{grant_id}` — expect 204.
4. Repeat step 2 — expect `[]` again, immediately (FR-008, no grace period).
5. As a non-administrator, attempt step 1 — expect 403.

## Validation Scenario 3 — Retention and deletion (User Story 4)

1. `PUT /api/projects/{project_a_id}/memory/retention-policy` with `{ "window_days": 0 }` (or a
   short window achievable in a test) — expect 200.
2. `GET /api/projects/{project_a_id}/memory` — expect the earlier record now excluded (FR-011).
3. Re-grant (Scenario 2 step 1) and repeat Scenario 2 step 2 — expect the expired record excluded
   there too (FR-011 applies uniformly, User Story 4 scenario 3).
4. Create a new record, `DELETE /api/projects/{project_a_id}/memory/{record_id}` — expect 204,
   immediately excluded from subsequent GETs (FR-012).

## Expected Outcome

All scenarios pass with zero cross-project reads succeeding without an active grant, and zero
expired/deleted records ever returned through any retrieval path.
