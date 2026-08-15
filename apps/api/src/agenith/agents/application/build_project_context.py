"""Builds a run's per-Project context summary (feature 012, FR-016/FR-017; extended by feature
014 to also read the Project's durable memory, FR-002/FR-003).

Structural cross-Project isolation: this function only ever calls Project-scoped repository
methods (006's `list_ideas_for_project(project_id)`, 014's `retrieve_memory(project_id)`) — there
is no code path here that can read another Project's data, and no parameter exists that could
widen the scope beyond `project_id`.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.retrieve_memory import retrieve_memory
from agenith.ideas.infrastructure.repository import IdeaRepository

_MAX_TITLES = 5
_MAX_MEMORY_RECORDS = 3


def build_project_context(db: DbSession, project_id: uuid.UUID, run_id: uuid.UUID | None = None) -> str:
    ideas = IdeaRepository(db).list_ideas_for_project(project_id)
    if not ideas:
        idea_summary = "No Ideas exist in this Project yet."
    else:
        titles = [idea.title for idea in ideas[:_MAX_TITLES]]
        idea_summary = f"{len(ideas)} Idea(s) in this Project. Recent: " + "; ".join(titles)
        if len(ideas) > _MAX_TITLES:
            idea_summary += f" (+{len(ideas) - _MAX_TITLES} more)"

    # Logs a memory-read Step against `run_id` when given (FR-003) — provenance-visible per FR-002.
    memory_records = retrieve_memory(db, project_id, run_id=run_id)
    if not memory_records:
        memory_summary = "No prior memory recorded for this Project yet."
    else:
        recent = memory_records[-_MAX_MEMORY_RECORDS:]
        memory_summary = f"{len(memory_records)} memory record(s). Most recent: " + " | ".join(
            f"[{m.created_at.isoformat()}] {m.content}" for m in recent
        )

    return f"{idea_summary}\n{memory_summary}"
