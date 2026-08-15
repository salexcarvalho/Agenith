"""Requests agent-drafting assistance on a context's narrative content (feature 015, FR-004/FR-006).

Triggers 012's existing agent-run infrastructure at GENERATE risk class only — the fixed
"Specification Reviewer" agent/skill (PRD §13's catalog already has a purpose-built match, no new
agent/skill introduced). A failure here (agent not enabled for the Project, or the run itself
failing/partial because 011's gateway is unavailable) MUST NOT corrupt the context or block export
with member-authored content (FR-006) — this function returns `None` on any such failure rather
than raising, and the caller (the route) surfaces the contract's 200-degraded response instead of
creating a pending suggestion.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.get_run_timeline import get_run_timeline
from agenith.agents.application.start_run import start_run
from agenith.agents.domain.entities import RunStatus
from agenith.agents.domain.errors import AgentNotEnabled, UnknownAgent
from agenith.speckit.domain.entities import SpecKitDraftSuggestion
from agenith.speckit.infrastructure.repository import SpecKitRepository

_DRAFT_ASSISTANCE_AGENT_ID = "specification-reviewer"
_DRAFT_ASSISTANCE_SKILL_ID = "review_spec"


def request_draft_assistance(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    context_id: uuid.UUID,
    instruction: str,
) -> SpecKitDraftSuggestion | None:
    try:
        run = start_run(
            db,
            encryption_key,
            actor_user_id,
            project_id,
            _DRAFT_ASSISTANCE_AGENT_ID,
            _DRAFT_ASSISTANCE_SKILL_ID,
            instruction,
        )
    except (UnknownAgent, AgentNotEnabled):
        return None

    if run.status != RunStatus.COMPLETED:
        # PARTIAL/FAILED both mean the single GENERATE step itself failed (011's gateway was
        # unavailable) — this must surface as "unavailable" (FR-006), never as a suggestion
        # whose content is an error message.
        return None

    timeline = get_run_timeline(db, run.id)
    if timeline is None or not timeline.artifacts:
        return None

    suggested_content = timeline.artifacts[-1].content
    repo = SpecKitRepository(db)
    return repo.create_draft_suggestion(context_id=context_id, source_run_id=run.id, suggested_content=suggested_content)
