# Quickstart: AI Provider & Model Catalog

## Prerequisites

- 003/004 design artifacts available (Organization/Workspace, RBAC). An Organization with an OWNER
  and at least one Workspace.

## Validation Scenario 1 — Configure and mask a credential (User Story 1)

1. As the Organization OWNER, `POST /api/organizations/{org_id}/ai/providers/openai/credential`
   with a valid-format key — expect 201, response contains `masked_display` only.
2. `GET /api/organizations/{org_id}/ai/providers` — expect the provider listed, masked.
3. As a non-OWNER Organization member, repeat step 1 — expect 403.
4. Rotate: repeat step 1 with a new key — expect 200, `updated_at` changes, `masked_display`
   reflects the new key's last 4 characters.

## Validation Scenario 2 — Catalog fail-closed default (User Story 2)

1. `POST /api/organizations/{org_id}/ai/catalog` with `{ "provider": "openai", "model_id":
   "gpt-4.1", "capabilities": {...} }` — expect 201, `"enabled": false`.
2. `GET /api/workspaces/{workspace_id}/ai/effective-catalog` — expect the entry NOT present (still
   disabled).
3. `PATCH /api/organizations/{org_id}/ai/catalog/{entry_id}` with `{ "enabled": true }` — expect
   200.
4. Repeat step 2 — expect the entry now present.
5. `DELETE` the provider credential (Scenario 1's provider) — expect the catalog entry auto-disabled
   (FR-010); repeat step 2 — expect the entry no longer present.

## Validation Scenario 3 — Workspace override narrow-only (User Story 3)

1. With an Organization-enabled model (Scenario 2), attempt `PUT
   /api/workspaces/{workspace_id}/ai/overrides/{catalog_entry_id}` without override permission
   granted — expect 403 `override_not_permitted`.
2. As Organization OWNER, `PATCH /api/workspaces/{workspace_id}/ai/override-permission` with `{
   "permitted": true }` — expect 200.
3. Repeat step 1 — expect 201.
4. `GET /api/workspaces/{workspace_id}/ai/effective-catalog` for this Workspace — expect the model
   absent; for a *different* Workspace in the same Organization — expect it still present.
5. Attempt to use an override endpoint to enable a model the Organization has never enabled (direct
   API manipulation) — expect rejection, proving the narrow-only invariant (FR-012) holds
   structurally (no such endpoint exists — overrides only ever disable, per data-model.md Decision
   3).

## Expected Outcome

All scenarios pass with zero raw credential values ever appearing in any response, log, or audit
entry — verified alongside the encryption round-trip test in the automated suite.
