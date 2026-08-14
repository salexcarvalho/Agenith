# Data Model: AI Provider & Model Catalog

## AiProviderCredential

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| organization_id | UUID (FK → Organization) | |
| provider | enum(`openai`,`anthropic`,`google`,`nvidia`) | Extensible — new providers added as enum values / registry entries, not schema changes to unrelated columns (FR-001) |
| encrypted_value | bytes | Fernet-encrypted API key (research.md Decision 1) |
| masked_display | string | e.g., last 4 chars, computed at write time, safe to return (FR-003) |
| configured_by | UUID (FK → User) | Always an Organization OWNER (FR-005) |
| created_at | timestamptz | |
| updated_at | timestamptz | Bumped on rotation (FR-004) |

Unique constraint: `(organization_id, provider)` — one credential per provider per Organization.

## AiModelCatalogEntry

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| organization_id | UUID (FK → Organization) | |
| provider_credential_id | UUID (FK → AiProviderCredential) | Model can't exist without a credential row (FR-008) |
| model_id | string | Provider-specific model identifier (e.g., `gpt-4.1`) |
| capabilities | jsonb | Context window, streaming support, etc. (FR-006) — structured metadata, not free text |
| enabled | boolean | Default `false` (FR-007, fail-closed) |
| registered_by | UUID (FK → User) | |
| created_at | timestamptz | |
| updated_at | timestamptz | |

Unique constraint: `(organization_id, provider_credential_id, model_id)`.

## AiWorkspaceModelOverride

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| workspace_id | UUID (FK → Workspace) | |
| catalog_entry_id | UUID (FK → AiModelCatalogEntry) | |
| disabled_by | UUID (FK → User) | Workspace OWNER/ADMIN (FR-012) |
| created_at | timestamptz | |

Presence of a row = "this model is narrowed off for this Workspace" (research.md Decision 3, a
delta/narrow-only table — no `enabled` boolean here, since there is nothing to enable beyond the
Organization's own state).

## WorkspaceOverridePermission (extends Workspace, or a small companion table)

| Field | Type | Notes |
|---|---|---|
| workspace_id | UUID (FK → Workspace, PK) | |
| override_permitted | boolean | Default `false` — Organization OWNER must explicitly grant (FR-011, FR-013) |
| granted_by | UUID (FK → User) | |
| granted_at | timestamptz, nullable | Null until first granted |

## Effective Catalog Computation (read-model, not a stored table)

```text
effective_catalog(workspace_id) =
  { entry IN AiModelCatalogEntry WHERE organization_id = workspace.organization_id AND enabled = true }
  MINUS
  { entry WHERE EXISTS AiWorkspaceModelOverride(workspace_id, entry.id) }
```

This is always computed, never stored, so there is no risk of it drifting from the underlying
Organization-catalog/override state (no cache-invalidation concern).

## Relationships Summary

```text
Organization (003) 1───* AiProviderCredential
AiProviderCredential 1───* AiModelCatalogEntry
Organization 1───* AiModelCatalogEntry (via provider_credential_id → organization_id, denormalized for query convenience)
Workspace (003) 1───1 WorkspaceOverridePermission
Workspace 1───* AiWorkspaceModelOverride
AiWorkspaceModelOverride *───1 AiModelCatalogEntry
```
