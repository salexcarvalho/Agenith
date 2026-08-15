"""Requests AI-assisted drafting of an issue title/body from a Task's content (feature 016,
FR-005/FR-006/FR-007). Triggers 012's existing agent-run infrastructure at GENERATE risk class —
the fixed "Task Writing Assistant" agent/skill (PRD §13's catalog already has a purpose-built
match). A failure (agent not enabled, or the run itself failing because 011's gateway is
unavailable) MUST NOT block manual title/body entry (FR-007) — this returns `None` rather than
raising; the caller surfaces a degraded response and the member authors content by hand instead.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.get_run_timeline import get_run_timeline
from agenith.agents.application.start_run import start_run
from agenith.agents.domain.entities import RunStatus
from agenith.agents.domain.errors import AgentNotEnabled, UnknownAgent

_DRAFT_AGENT_ID = "task-writing-assistant"
_DRAFT_SKILL_ID = "draft_task"


def request_issue_draft(
    db: DbSession, encryption_key: str, actor_user_id: uuid.UUID, project_id: uuid.UUID, instruction: str
) -> str | None:
    try:
        run = start_run(db, encryption_key, actor_user_id, project_id, _DRAFT_AGENT_ID, _DRAFT_SKILL_ID, instruction)
    except (UnknownAgent, AgentNotEnabled):
        return None

    if run.status != RunStatus.COMPLETED:
        return None

    timeline = get_run_timeline(db, run.id)
    if timeline is None or not timeline.artifacts:
        return None
    return timeline.artifacts[-1].content
