# Research: AI Gateway, Usage & Cost

## Decision 1: No new retry/backoff dependency — manual bounded loop over existing `httpx`

**Decision**: Implement FR-004's bounded timeout/retry using `httpx`'s native timeout support plus a
small hand-written retry loop (fixed max attempts, e.g., linear or simple exponential delay computed
inline), rather than adding a dedicated retry library (`tenacity` or similar).

**Rationale**: `httpx` is already a dependency (verified in `apps/api/pyproject.toml`). The retry
need here is narrow (bounded attempts on a provider HTTP call) and does not warrant a new dependency
— consistent with the "no new dependency unless genuinely needed" precedent 003-009 established
(010 was the one genuine exception, for encryption, which has no reasonable hand-rolled
alternative — retry logic does).

**Alternatives considered**: `tenacity` — rejected as unnecessary weight for a requirement fully
satisfiable with a ~15-line helper function.

## Decision 2: Provider adapters as a common interface, isolated under `ai/domain/adapters/`

**Decision**: Define a `ProviderAdapter` protocol (domain layer, framework-free) with one
implementation per provider (`openai_adapter.py`, etc.), each translating the gateway's normalized
request into that provider's specific HTTP call shape and translating the response back to the
normalized shape.

**Rationale**: Directly implements Constitution VII (domain rules don't depend on vendors) — the
gateway orchestration logic (`gateway.py`) never sees provider-specific request/response formats,
only the normalized interface. This mirrors 010's `provider_registry.py` pattern (adapter-based
provider identification), extending it from "identify a provider" to "actually call a provider."

**Alternatives considered**: A single monolithic gateway function with provider-specific branches
inline — rejected as directly violating Constitution VII and making it harder to add a future
provider without touching existing provider logic (FR-001's "add a provider without changing
existing integrations" requirement, carried over from 010's FR-001).

## Decision 3: Usage record creation happens gateway-side, not adapter-side

**Decision**: `AiUsageRecord` creation is orchestrated by `gateway.py` (domain/application layer)
after an adapter call returns (success or failure), not by each adapter individually.

**Rationale**: Centralizing usage-record creation in one place guarantees FR-006/FR-007's precise
timing rule ("exactly one record per invocation that reaches a provider, zero for pre-dispatch
rejections") holds uniformly across all four providers, rather than requiring each adapter
implementation to correctly replicate that logic — a single point of correctness enforcement,
consistent with 009's Decision 3 (structural invariant over procedural duplication) applied here to
a different concern.

**Alternatives considered**: Each adapter creates its own usage record — rejected as duplicating
timing-sensitive logic across 4 (and growing) adapter implementations, increasing the risk that a
future adapter gets the FR-006/FR-007 boundary wrong.

## Decision 4: No local token-counting/tokenizer dependency

**Decision**: The system trusts provider-reported token counts as-is (spec's Edge Cases, FR
Assumptions) — no local tokenizer library (e.g., `tiktoken`) is introduced to independently verify
or estimate token counts when a provider doesn't report them.

**Rationale**: Spec's Assumptions explicitly scope this out ("no local tokenizer cross-check
required"). Adding a tokenizer dependency would only be justified if the feature needed to estimate
cost for providers that don't report usage — not a stated requirement here (FR-009 already handles
the no-pricing-metadata case; a provider not reporting tokens at all results in a null token count,
handled the same way pricing-unavailable is handled).

**Alternatives considered**: `tiktoken` (OpenAI's tokenizer) for pre-flight estimation — rejected as
solving a problem the spec doesn't ask this feature to solve, and as provider-specific (only
accurate for OpenAI-family tokenization, not Anthropic/Google/NVIDIA), which would violate
Constitution VII if leaned on for cross-provider estimates.
