# Implementation Plan: AI Gateway, Usage & Cost

**Branch**: `011-ai-gateway-usage-cost` | **Date**: 2026-08-13 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/011-ai-gateway-usage-cost/spec.md`

## Summary

Extends the `ai` backend module (010) with a unified invocation gateway (`AiGateway`), per-provider
adapters (OpenAI/Anthropic/Google Gemini/NVIDIA, matching 010's registry), an immutable
`AiUsageRecord` ledger, `AiPricingMetadata`, and a basic usage/cost dashboard. The gateway enforces
010's effective-catalog eligibility at invocation time (defense in depth alongside 010's own
selection-time enforcement). No product-facing chat UI is built — this feature's own tests exercise
the gateway via a minimal internal trigger endpoint, since 012 (agents/skills/runs) is the first
feature that will call it from a real user-facing flow.

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged). Minimal frontend: a usage/cost dashboard
view only (User Story 4) — no chat/invocation UI (that's 012's scope).

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, `httpx` (already present — used for
provider HTTP calls, its built-in timeout support covers FR-004's bounded-timeout requirement). No
new dependency: a manual bounded-retry loop (fixed max attempts, no exponential-backoff library
needed at this feature's scope) is sufficient and avoids adding a retry-specific package
(`tenacity` or similar) for a need `httpx` + a small helper function already covers.

**Storage**: PostgreSQL — 2 new tables: `AiUsageRecord` (immutable, FR-014), `AiPricingMetadata`. No
Redis usage — usage records are durable audit data, not ephemeral, and this feature's scale does not
require a write-buffering layer.

**Testing**: pytest + FastAPI TestClient, following 002-010's pattern, plus provider-adapter tests
using mocked HTTP responses (no live provider calls in the test suite — consistent with 010's
own no-live-connectivity-check precedent).

**Target Platform**: Linux server (Docker Compose), unchanged.

**Project Type**: Backend-heavy feature with a minimal frontend dashboard (smaller UI surface than
009, comparable to 010's admin panel).

**Performance Goals**: Gateway latency overhead (normalization/routing logic) MUST be negligible
relative to provider call latency — no specific numeric target, since actual latency is
provider-dominated and out of this feature's control (consistent with Constitution's avoidance of
unfounded numeric targets elsewhere in this session's specs).

**Constraints**: FR-006/FR-007 require usage-record creation to be tied precisely to "reached a
provider," not to request initiation — the catalog-eligibility check (FR-003) MUST happen before any
usage record is created. FR-014 requires no update path ever exists for a created usage record.

**Scale/Scope**: Extends the existing `ai` module (010) rather than creating a new one — gateway,
adapters, usage, pricing, and dashboard all belong to the same module boundary as provider/catalog
management, consistent with `ARCHITECTURE.md`'s single `ai` module naming.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FR-015 explicitly prohibits autonomous gateway self-triggering; every invocation requires an identifiable calling context |
| III | Human-in-the-loop is a domain primitive | Pass | No approval/execution autonomy added here — this feature is infrastructure, 013 (approval engine) governs when/whether an invocation is allowed to happen at all |
| IV | Tenant and project isolation | Pass | FR-013 scopes all usage/cost data to the viewer's authorized org/workspace/project |
| V | API-first architecture | Pass | Dashboard consumes a versioned backend API |
| VI | Modular monolith before microservices | Pass | Extends the existing `ai` module (010), matching `ARCHITECTURE.md` |
| VII | Domain rules do not depend on vendors | Pass | Gateway's domain layer has no provider-specific logic; adapters are the only vendor-aware layer, isolated in infrastructure |
| VIII | Administrator-governed AI | Pass | This feature is the direct implementation of "AI usage MUST capture provider/model/usage/latency/cost estimates when available" |
| IX | Agents and skills are controlled capabilities | N/A | No agent/skill execution in this feature (012's scope); `agent_id`/`skill_id`/`run_id` are inert hooks only |
| X | Data changes are migration-first | Pass | 2 new tables via Alembic migration |
| XI | Security by default | Pass | FR-003 rejects unauthorized-model invocation before any provider call; FR-013 non-enumeration |
| XII | Auditability and traceability | Pass | This feature's entire purpose is the auditable usage ledger (FR-006, FR-014 immutability) |
| XIII | i18n from first UI implementation | Pass | Dashboard text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | Dashboard reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra; provider calls are outbound HTTPS via existing `httpx` |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | Extends `ai` module's existing contract surface (010) additively |
| XVIII | Source-of-truth is explicit | Pass | PostgreSQL sole source of truth for usage/pricing state |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/011-ai-gateway-usage-cost/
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
├── api/                # ADDS: routes for gateway invoke (internal-trigger), usage query,
│                       # dashboard aggregates, pricing metadata CRUD
├── application/         # ADDS: invoke_gateway.py, record_usage.py, calculate_cost.py,
│                       # get_usage_dashboard.py, manage_pricing_metadata.py
├── domain/              # ADDS: gateway.py (provider-agnostic invocation orchestration,
│                       # catalog-eligibility check), adapters/ (openai_adapter.py,
│                       # anthropic_adapter.py, google_adapter.py, nvidia_adapter.py — each
│                       # implementing a common ProviderAdapter interface), errors.py additions
│                       # (`ModelNotEligible`, `ProviderCallFailed`)
└── infrastructure/      # ADDS: models.py additions (AiUsageRecord, AiPricingMetadata),
                        # repository.py additions, http_client.py (shared httpx client config)

apps/api/tests/ai/        # ADDS: test_gateway.py, test_adapters.py (mocked HTTP), test_usage.py,
                          # test_cost_calculation.py, test_dashboard.py

apps/api/migrations/versions/
└── <rev>_ai_usage_pricing_tables.py

apps/web/src/features/ai-admin/    # EXTENDS 010's feature directory (same admin surface)
├── UsageDashboard.tsx
├── PricingMetadataForm.tsx
└── i18n/messages.ts (extended)
```

**Structure Decision**: Extends the existing `ai` module and `ai-admin` frontend feature directory
from 010, rather than creating new ones — gateway/usage/cost are the same module boundary per
`ARCHITECTURE.md`. `adapters/` is a new subdirectory under `ai/domain/` isolating all
provider-specific request/response translation, keeping `gateway.py` itself vendor-agnostic
(Constitution VII).

## Testing Strategy

Per Constitution XI/XII and FR-003/FR-006/FR-007/FR-014, tests are required. Minimum scenarios
beyond standard positive-path CRUD:

1. **Catalog-eligibility enforcement at invocation time**: invoking a model outside the caller's
   effective catalog is rejected before any adapter/provider call is made, and produces no usage
   record (FR-003, FR-007, SC-002).
2. **Usage record creation on success and failure**: both a successful and a failed (post-dispatch)
   provider call produce exactly one usage record each; a pre-dispatch rejection produces none
   (FR-006, FR-007, SC-001).
3. **Bounded retry**: a simulated repeatedly-failing provider call retries a bounded number of times
   then fails cleanly, producing one usage record reflecting the final failure (FR-004, Edge Cases).
4. **Error normalization**: each provider adapter's distinct error format is translated into the
   same normalized error shape (FR-005).
5. **Cost calculation with and without pricing metadata**: a priced model produces a numeric
   estimate; an unpriced model produces an explicit "unavailable" marker, never zero (FR-008, FR-009).
6. **Cost estimate immutability under pricing change**: changing pricing metadata after a usage
   record exists does not alter that record's already-calculated estimate (FR-011).
7. **Usage record immutability**: no code path can update a usage record's captured fields after
   creation (FR-014, SC-005).
8. **Tenant isolation on usage/dashboard data**: a user without access to an org/workspace/project
   cannot query or view its usage/cost data, non-enumerating (FR-013, SC-003).
9. **Cost-estimate labeling**: every API/UI surface displaying a cost figure includes an explicit
   estimate label (FR-010, SC-004).

## Complexity Tracking

*No violations — table omitted.*
