# Implementation Plan: AI Provider & Model Catalog

**Branch**: `010-ai-provider-model-catalog` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/010-ai-provider-model-catalog/spec.md`

## Summary

Adds a new `ai` backend module (matching `ARCHITECTURE.md`'s named module list) holding
`AiProviderCredential` (encrypted at rest), `AiModelCatalogEntry`, and `AiWorkspaceModelOverride`.
Administrator scope is Organization OWNER (human-confirmed), with narrowing-only Workspace
overrides gated by an explicit per-Workspace permission flag. No AI provider is actually invoked in
this feature — adapters here are configuration-only (011 does invocation). Authorization reuses
004's capability matrix, extended with an Organization-OWNER-only credential-management capability
(a stricter tier than any prior feature's capability, since even Project-Manager-equivalent roles
must not manage credentials, per FR-005).

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged). No frontend UI required by this feature's
own acceptance criteria (administrator-facing configuration can be a thin Web form, but the spec's
Success Criteria are all backend-enforceable; a minimal admin UI is included in scope per Story
1-3's UI-implied acceptance scenarios, consistent with 006/007's precedent of building the needed UI
alongside the API when a human-facing action is core to the story).

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic (all reused). **New dependency**:
`cryptography` (Python `cryptography` package, Fernet or AES-GCM symmetric encryption) — genuinely
needed and not previously present in `apps/api/pyproject.toml` (verified: `argon2-cffi` is
password-hashing only, not reversible encryption, and FR-002/FR-004 require a *decryptable* stored
credential so it can later be used for invocation in 011 — hashing is insufficient). This is the
first feature this session to introduce a justified new backend dependency (003-009 all confirmed no
new dependency was needed; here one genuinely is).

**Storage**: PostgreSQL — 3 new tables: `AiProviderCredential`, `AiModelCatalogEntry`,
`AiWorkspaceModelOverride`. No Redis usage (credentials/catalog are durable configuration, not
ephemeral).

**Testing**: pytest + FastAPI TestClient against real PostgreSQL, following 002-009's pattern, plus
a dedicated encryption round-trip test (encrypt→store→retrieve→decrypt without ever exposing
plaintext in a response).

**Target Platform**: Linux server (Docker Compose), unchanged.

**Project Type**: Backend API feature with a minimal admin-facing Web UI (credential
configure/rotate form, catalog enable/disable list) — smaller UI surface than 005/009, reusing
005's i18n/theme/shell rather than introducing new UI infrastructure.

**Performance Goals**: No new performance target — configuration CRUD, not a hot path (011's
invocation gateway is the hot path).

**Constraints**: FR-003 requires raw credential values never appear in any response body, error
message, or log line (mirroring 008's FR-011 credential-exposure discipline exactly). FR-008/FR-010
require fail-closed cross-entity consistency (model can't stay enabled without a live credential).

**Scale/Scope**: 1 new backend module (`ai`: credential/catalog/override), extends 004's capability
matrix with a new stricter-than-usual Organization-OWNER-only tier, minimal admin Web UI.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | No autonomous credential/catalog changes; every action requires an identifiable Organization OWNER actor |
| III | Human-in-the-loop is a domain primitive | Pass | Model enablement is entirely administrator-driven, no AI self-service enablement |
| IV | Tenant and project isolation | Pass | FR-016 non-enumeration at Organization-membership boundary; credentials/catalog scoped per-Organization, overrides scoped per-Workspace within that Organization |
| V | API-first architecture | Pass | Admin Web UI consumes a versioned backend API; no UI-only business logic |
| VI | Modular monolith before microservices | Pass | `ai` matches `docs/architecture/ARCHITECTURE.md` line 59's named module list (verified via grep) |
| VII | Domain rules do not depend on vendors | Pass | Provider registry is adapter-based (FR-001); domain layer has no OpenAI/Anthropic/Google/NVIDIA-specific logic, only a provider-identifier string and format-validation rules |
| VIII | Administrator-governed AI | Pass | This feature is the direct implementation of this principle — Organization OWNER defines credentials and enabled catalog (human-confirmed scope) |
| IX | Agents and skills are controlled capabilities | N/A | No agent/skill execution in this feature (012's scope) |
| X | Data changes are migration-first | Pass | All 3 tables via Alembic migration |
| XI | Security by default | Pass | Encryption at rest (FR-002), fail-closed default-disabled catalog (FR-007), format validation before persistence (FR-015) |
| XII | Auditability and traceability | Pass | FR-014 requires an audit entry for every credential/catalog mutation, explicitly excluding credential values |
| XIII | i18n from first UI implementation | Pass | Minimal admin UI text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | Admin UI reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra; `cryptography` is a pure-Python-wheel dependency, no new service |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New module, no existing contract touched |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for credential/catalog/override state (encrypted, not delegated to an external secrets manager in this feature's scope) |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched by this feature |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.** The new `cryptography` dependency is
justified (Technical Context) and does not require a Complexity Tracking entry — it is a narrowly-
scoped, single-purpose addition directly required by FR-002/FR-003's stated guarantees, not a
architectural complexity increase.

## Project Structure

### Documentation (this feature)

```text
specs/010-ai-provider-model-catalog/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/ai/
├── api/            # routes: provider credential configure/rotate/list, catalog register/
│                   # enable/disable/list, workspace override grant/set/list
├── application/    # configure_provider_credential.py, rotate_provider_credential.py,
│                   # register_model.py, enable_model.py, disable_model.py,
│                   # grant_workspace_override_permission.py, set_workspace_override.py,
│                   # get_effective_catalog.py (Organization catalog minus Workspace narrowing)
├── domain/         # entities.py (AiProviderCredential, AiModelCatalogEntry,
│                   # AiWorkspaceModelOverride), errors.py (NoCredentialForProvider,
│                   # OverrideNotPermitted, WidenAttemptRejected, InvalidKeyFormat),
│                   # provider_registry.py (adapter interface + OpenAI/Anthropic/Google/NVIDIA
│                   # identifier + format-validation rules, no live API calls)
└── infrastructure/ # models.py (3 tables, encrypted column), repository.py,
                    # encryption.py (Fernet/AES-GCM wrapper, key sourced from app config/secret)

apps/api/tests/ai/

apps/api/migrations/versions/
└── <rev>_ai_provider_catalog_tables.py

apps/web/src/features/ai-admin/
├── ProviderCredentialForm.tsx   # configure/rotate, masked display only
├── ModelCatalogList.tsx          # register/enable/disable
├── WorkspaceOverridePanel.tsx    # grant permission + narrow catalog
└── i18n/messages.ts
```

**Structure Decision**: One new backend module (`ai`), matching `ARCHITECTURE.md`. Encryption logic
isolated in `infrastructure/encryption.py` (a plan-level implementation detail, not exposed to
domain/application layers, which only see "encrypted blob in, decrypted value for provider-call use
out" — keeping FR-002/FR-003's guarantee enforceable at a single point). One new minimal frontend
feature directory, smaller than 009's, reusing 005's shell/theme/i18n.

## Testing Strategy

Per Constitution XI/XII and FR-003/FR-008/FR-010/FR-012/FR-014, tests are required. Minimum
scenarios beyond standard positive-path CRUD:

1. **Credential non-exposure**: every read/list endpoint touching `AiProviderCredential` — response
   body, error body, and log output — never contains the raw credential value (SC-001, mirrors 008's
   FR-011 credential-exposure test pattern).
2. **Encryption round-trip**: a stored credential decrypts back to its original plaintext value when
   read internally for (future) provider use, proving the encryption mechanism is reversible, not a
   one-way hash.
3. **Fail-closed model enablement**: a model cannot be enabled against a provider with no stored
   credential (FR-008); disabling/removing a credential cascades to disable dependent catalog entries
   (FR-010) (SC-002).
4. **Role restriction**: non-OWNER Organization members are denied credential configuration/viewing;
   Workspace-level override attempts without granted permission are denied (FR-005, FR-013) (SC-003).
5. **Override narrow-only invariant**: a Workspace override can disable an Organization-enabled
   model but can never make a model selectable that the Organization has not enabled (FR-012) (SC-005).
6. **Audit completeness**: every credential/catalog mutation produces an audit entry with no
   credential value present (FR-014) (SC-004).
7. **Format validation**: malformed API key submissions are rejected before persistence, no partial
   record created (FR-015).
8. **Tenant isolation**: non-enumerating denial for unauthorized Organization-membership access to
   provider/catalog data (FR-016), matching 002-009's established pattern.

## Complexity Tracking

*No violations — table omitted. The `cryptography` dependency addition is justified inline in
Technical Context and Constitution Check, not tracked here since it introduces no architectural
complexity beyond a single infrastructure-layer wrapper module.*
