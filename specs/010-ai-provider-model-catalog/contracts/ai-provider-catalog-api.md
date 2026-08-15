# API Contract: AI Provider & Model Catalog

All endpoints require an authenticated session (`get_current_session`, reused from 001/002). Every
credential-management endpoint additionally requires Organization OWNER role (FR-005) — a stricter
check than the standard capability-matrix lookup, since no other role may ever pass it. Catalog-read
endpoints require standard Organization/Workspace membership. Non-enumerating 404 applies at the
Organization-membership boundary (FR-016); once membership is established, a role-insufficient
action returns 403 (not 404), since the Organization's/provider's existence is already legitimately
known to the requester (spec's User Story 1 scenario 4 rationale).

> **T048 review note**: routes below were corrected to drop the `/api/` prefix this draft
> originally used — no feature in this codebase (001-009) mounts routers under `/api/`; every
> router in `main.py` is included at the application root. Verified against the actual
> `agenith.ai.api.router` implementation, not assumed from precedent.

## POST /organizations/{org_id}/ai/providers/{provider}/credential

Configure (first time) or rotate (subsequent) a provider credential. Body: `{ "api_key": "..." }`.

**201/200** `{ "provider", "masked_display", "configured_by", "updated_at" }` — never the raw key.

**400** Malformed key format for this provider (FR-015).

**403** Requester is not this Organization's OWNER.

**404** No Organization membership (non-enumerating).

## GET /organizations/{org_id}/ai/providers

Lists configured providers for the Organization (masked only).

**200** `[{ "provider", "masked_display", "configured_at", "model_count" }]`

**404** No Organization membership.

## DELETE /organizations/{org_id}/ai/providers/{provider}/credential

Removes a provider credential; cascades to disable dependent catalog entries (FR-010).

**204** No content.

**403** Requester is not this Organization's OWNER.

**404** No Organization membership, or provider not configured.

## POST /organizations/{org_id}/ai/catalog

Registers a model. Body: `{ "provider", "model_id", "capabilities": {...} }`.

**201** `{ "id", "provider", "model_id", "capabilities", "enabled": false }` (FR-007 default).

**400** `no_credential_for_provider` — provider has no configured credential (FR-008).

**403** Requester is not this Organization's OWNER.

## PATCH /organizations/{org_id}/ai/catalog/{entry_id}

Body: `{ "enabled": true|false }`.

**200** Updated entry.

**400** `no_credential_for_provider` if attempting to enable against a since-removed credential.

**403** Requester is not this Organization's OWNER.

**404** Entry not found in this Organization.

## GET /organizations/{org_id}/ai/catalog

Lists the Organization's full catalog (all entries, any enabled state) — administrator view.

**200** `[{ "id", "provider", "model_id", "capabilities", "enabled" }]`

**403** Requester is not this Organization's OWNER (this is the admin view; the effective-catalog
view below is the user-facing one).

## GET /workspaces/{workspace_id}/ai/effective-catalog

Lists the *effective* catalog for a Workspace (Organization-enabled minus Workspace-narrowed,
data-model.md's computed read-model) — this is what any Workspace member sees when selecting a
model in a future feature (011+).

**200** `[{ "id", "provider", "model_id", "capabilities" }]` (only enabled-and-not-overridden
entries appear; no `enabled` field needed since only eligible entries are listed).

**404** No Workspace membership.

## PATCH /workspaces/{workspace_id}/ai/override-permission

Organization OWNER grants/revokes override permission for a Workspace. Body: `{ "permitted":
true|false }`.

**200** `{ "workspace_id", "override_permitted" }`.

**403** Requester is not the parent Organization's OWNER.

## PUT /workspaces/{workspace_id}/ai/overrides/{catalog_entry_id}

Workspace OWNER/ADMIN disables an Organization-enabled model for this Workspace.

**201** `{ "workspace_id", "catalog_entry_id", "disabled_by" }`.

**403** `override_not_permitted` — Organization has not granted override permission for this
Workspace (FR-013), or requester is not Workspace OWNER/ADMIN.

## DELETE /workspaces/{workspace_id}/ai/overrides/{catalog_entry_id}

Removes a Workspace's narrowing of a specific model (re-widens back to Organization's state — this
is removing the *override*, not widening the Organization's catalog, so it does not violate FR-012's
invariant).

**204** No content.

**403** `override_not_permitted`, or requester is not Workspace OWNER/ADMIN.
