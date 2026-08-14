# Research: Approval Engine

## Decision 1: Policy resolution is a plain lookup matrix, no rules-engine dependency

**Decision**: `policy_matrix.py` implements a direct lookup: given (scope, risk_class), find the
most specific configured `ApprovalPolicy` row, falling back to the hard-coded FR-004 default table
if none exists. No general-purpose rules/policy engine library is introduced.

**Rationale**: The decision space is small and fully enumerable (4 autonomy levels × 6 risk
classes × a bounded scope hierarchy) — a rules engine would add complexity with no corresponding
flexibility need this feature's requirements actually call for. Consistent with the codebase-wide
"no new dependency unless genuinely needed" precedent.

**Alternatives considered**: A generic policy/rules engine (e.g., OPA-style) — rejected as
significant infrastructure weight for a lookup table with two hard-coded floor exceptions
(FR-003).

## Decision 2: `check_policy()` is decoupled from `agents` (012) — a standalone service function

**Decision**: The policy-check function lives entirely in `approvals/application/check_policy.py`,
taking a risk class, scope identifiers, and an opaque action-context payload — it has no import
dependency on 012's `agents` module, and 012 requires no code change for 013 to exist.

**Rationale**: 012's spec explicitly frames risk-class escalation as "a future spec-level decision
for whichever feature owns the action" — not something 013 grants by existing. Keeping the two
modules decoupled means 013 can be built, tested, and reviewed entirely independently of 012's
actual contents, and a future feature (whether it's a 012 skill upgrade or an entirely different
EXTERNAL_WRITE action like 016's GitHub integration) calls the same generic function.

**Alternatives considered**: Embedding approval-check logic inside `agents/domain/orchestrator.py`
— rejected as coupling a generic cross-cutting concern (approval gating) to one specific caller,
when PRD §14 frames it as applying to "agent/tool actions" broadly, not agents alone (016's GitHub
integration will also need this).

## Decision 3: `ApprovalDecision` keyed by `(request_id, approver_id)`, not a column on `ApprovalRequest`

**Decision**: Decisions are a separate table referencing `ApprovalRequest`, not `approved_by`/
`rejected_by` columns directly on the request.

**Rationale**: Directly implements FR-009's "schema supports future multi-approval without
migration redesign" requirement — a separate table can hold 0, 1, or N rows per request without any
schema change; a single-column design would require an actual migration (adding a join table) the
day multi-approval is needed, which is exactly what the backlog acceptance baseline asks this
feature to avoid.

**Alternatives considered**: A single `approved_by`/`decision` column pair on `ApprovalRequest` —
rejected as directly failing the stated acceptance baseline; would need a breaking schema change
(introducing a decisions table anyway) to ever support N approvals.

## Decision 4: No new dependency

**Decision**: No new backend or frontend package is introduced.

**Rationale**: Policy resolution is plain lookup (Decision 1). Approval inbox UI reuses 005/010's
established admin-panel patterns.

**Alternatives considered**: N/A — no candidate dependency met a genuine unmet need.
