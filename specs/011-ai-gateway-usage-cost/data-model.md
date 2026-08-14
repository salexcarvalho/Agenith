# Data Model: AI Gateway, Usage & Cost

## AiUsageRecord

Immutable after creation (FR-014) — no update method exists in the repository layer for this
entity's captured fields.

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| organization_id | UUID (FK → Organization) | |
| workspace_id | UUID (FK → Workspace) | |
| project_id | UUID, nullable (FK → Project) | Nullable — an invocation may occur at Workspace scope without a specific Project in this feature's minimal internal-trigger context |
| user_id | UUID (FK → User) | The human actor whose action initiated the invocation (FR-015) |
| provider | enum (10's provider enum, reused) | |
| model_id | string | 010's catalog model ID |
| input_tokens | integer, nullable | Null when provider doesn't report it |
| output_tokens | integer, nullable | |
| latency_ms | integer | Always recorded (measured by the gateway itself, not provider-dependent) |
| status | enum(`success`,`failure`) | |
| error_code | string, nullable | Normalized error code (FR-005) when status=failure |
| estimated_cost | numeric, nullable | Null = unavailable (no pricing metadata, FR-009), never confused with 0 |
| agent_id | UUID, nullable | Structural hook for 012 (always null in this feature) |
| skill_id | UUID, nullable | Structural hook for 012 (always null in this feature) |
| run_id | UUID, nullable | Structural hook for 012's AgentRun, PRD §15 (always null in this feature) |
| created_at | timestamptz | |

## AiPricingMetadata

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| organization_id | UUID (FK → Organization) | Reuses 010's Organization-OWNER-scoped administration |
| provider | enum | |
| model_id | string | |
| input_token_rate | numeric | Cost per input token (or per-1K/1M, a plan-level unit-scaling detail) |
| output_token_rate | numeric | |
| set_by | UUID (FK → User) | Organization OWNER (010's precedent) |
| created_at | timestamptz | |
| updated_at | timestamptz | Bumped on rate change — does NOT retroactively affect existing `AiUsageRecord.estimated_cost` values (FR-011) |

Unique constraint: `(organization_id, provider, model_id)`.

## Relationships Summary

```text
Organization (003) 1───* AiUsageRecord
Workspace (003) 1───* AiUsageRecord
Project (003) 0..1───* AiUsageRecord (nullable)
User (001) 1───* AiUsageRecord
AiModelCatalogEntry (010, via provider+model_id) ─── AiUsageRecord (logical reference, not FK —
  a usage record must remain readable even if a catalog entry is later removed/disabled, so this is
  a denormalized provider+model_id pair, not a hard foreign key, preserving FR-014's immutability
  guarantee independent of catalog lifecycle)
Organization 1───* AiPricingMetadata
```

## Note on catalog-entry decoupling

`AiUsageRecord` intentionally stores `provider`+`model_id` as plain values rather than a foreign key
to `AiModelCatalogEntry` (010). This is a deliberate design choice: usage records are a permanent
audit trail (FR-014) that must remain valid and readable even if the referenced catalog entry is
later disabled or its credential removed (010's FR-010 cascade) — an FK would either block that
cascade or require nullable-on-delete semantics that complicate the immutability guarantee. The
eligibility check itself (FR-003) still queries 010's live catalog at invocation time; only the
historical record is decoupled.
