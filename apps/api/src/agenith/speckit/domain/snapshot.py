"""The single denormalization helper used by both context assembly and export finalization
(feature 015, research.md Decision 2, FR-003/FR-013). Produces a structured Markdown string —
no templating-engine dependency (research.md Decision 4).

Approved-state eligibility (FR-002): only Ideas (006) in APPROVED or a later, non-terminal-reject
lifecycle state (APPROVED, PLANNED, IN_EXECUTION, DONE) are eligible — REJECTED/ARCHIVED/DRAFT/
PROPOSED/IN_REVIEW are excluded. Tasks (007) have no equivalent lifecycle/approval field in their
own data model (only Board/Column placement, which is not a semantic approval state) — so, absent
such a field, every Task the caller can reference (same-Project) is eligible; this is a deliberate
reading of an otherwise-unspecified case, not an oversight (spec.md/data-model.md do not define
what "approved" means for a Task).
"""
from __future__ import annotations

from agenith.ideas.domain.entities import Idea, IdeaState
from agenith.tasks.domain.entities import Task

APPROVED_OR_LATER_IDEA_STATES = frozenset(
    {IdeaState.APPROVED, IdeaState.PLANNED, IdeaState.IN_EXECUTION, IdeaState.DONE}
)


def is_idea_approved(idea: Idea) -> bool:
    return idea.state in APPROVED_OR_LATER_IDEA_STATES


def render_snapshot(ideas: list[Idea], tasks: list[Task]) -> str:
    lines = ["# Spec-Ready Context", ""]

    lines.append("## Ideas")
    if not ideas:
        lines.append("_None selected._")
    for idea in ideas:
        lines.append(f"### {idea.title} ({idea.state.value})")
        if idea.description:
            lines.append(idea.description)
        if idea.tags:
            lines.append(f"Tags: {', '.join(idea.tags)}")
        lines.append("")

    lines.append("## Tasks")
    if not tasks:
        lines.append("_None selected._")
    for task in tasks:
        lines.append(f"### {task.title}")
        if task.description:
            lines.append(task.description)
        if task.priority:
            lines.append(f"Priority: {task.priority}")
        lines.append("")

    return "\n".join(lines)
