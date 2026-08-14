# Research: Mobile Project Work

## Decision 1: "Move to column" action sheet/picker, not drag-and-drop

**Decision**: Task-move interaction (FR-008) uses a native action sheet or picker component (select
a Task, choose a target column from a list) rather than replicating Web's drag-and-drop interaction.

**Rationale**: Spec's own FR-008 explicitly states drag-and-drop replication is not required —
touch drag-and-drop is a substantially more complex interaction to build correctly (precise touch
targets, scroll-conflict handling) than a simple picker, and a picker is equally capable of
submitting the same underlying move request. Consistent with the backlog's "mobile-friendly
interaction" framing, not "identical interaction."

**Alternatives considered**: A touch-drag reordering library — rejected as unnecessary complexity
for a requirement that explicitly doesn't demand it; a picker fully satisfies FR-008's actual
acceptance criteria (same server-side effect, mobile-appropriate interaction).

## Decision 2: Shared `ai-assist/` trigger component, not per-screen duplication

**Decision**: One reusable component/hook implements "request assistance → show suggestion → accept/
decline," used identically by both the Idea editor and Task editor screens.

**Rationale**: The interaction pattern (User Story 4 scenarios 2-3) is identical regardless of which
entity is being edited — duplicating it per screen would risk the two copies drifting apart (e.g.,
one screen correctly requiring explicit acceptance, the other accidentally auto-applying). A single
shared component makes FR-013's guarantee structurally uniform.

**Alternatives considered**: Separate implementations per screen — rejected as an avoidable
duplication risk for a security/trust-relevant behavior (Constitution II/III).

## Decision 3: No new dependency

**Decision**: No new mobile package is introduced. List/detail/editor screens, the action-sheet
picker, and the AI-assist trigger are all built with standard React Native components plus 018's
existing foundation.

**Rationale**: No acceptance scenario requires drag-and-drop (Decision 1), rich-text editing beyond
what 006/007 already support (Edge Cases), or any other capability demanding a specialized library.

**Alternatives considered**: N/A — no candidate dependency met a genuine unmet need.
