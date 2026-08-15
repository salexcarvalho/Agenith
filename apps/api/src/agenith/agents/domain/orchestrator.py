"""Orchestrator delegation-suggestion logic (feature 012, US3, research.md Decision 3).

A direct, in-process function — no message bus, no event queue. Delegation never confers any
permission beyond what the requester/Project context already carries (FR-012): the caller is
responsible for passing that exact context through unchanged to whatever runs the delegated
sub-step, this module has no mechanism to elevate it.

Delegation targets are resolved by a simple keyword match against the request content — a
minimal, deterministic stand-in for real intent classification, sufficient for this feature's
own scope (no actual model call backs this feature's advisory output, per Decision 2/FR-014).
"""
from __future__ import annotations

_KEYWORD_TO_AGENT: dict[str, str] = {
    "security": "security-reviewer",
    "architecture": "solution-architect",
    "task": "task-writing-assistant",
    "documentation": "documentation-agent",
    "docs": "documentation-agent",
    "quality": "quality-reviewer",
    "spec": "specification-reviewer",
    "specification": "specification-reviewer",
    "product": "product-analyst",
    "plan": "project-planner",
    "idea": "idea-analyst",
    "github": "github-assistant",
}


def suggest_delegation(request_content: str) -> str | None:
    """Returns a target agent_id if the request content suggests delegation, else None."""
    lowered = request_content.lower()
    for keyword, agent_id in _KEYWORD_TO_AGENT.items():
        if keyword in lowered:
            return agent_id
    return None
