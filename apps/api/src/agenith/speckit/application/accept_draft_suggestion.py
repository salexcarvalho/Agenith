"""Accepts or declines a draft suggestion (feature 015, FR-005).

Accepting amends the context's `content_snapshot` — the only case where snapshot content changes
post-creation (accepting a suggestion is itself part of composing the context prior to export,
FR-003's clarification, not a retroactive change to already-exported content). Declining leaves the
context entirely unchanged.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.speckit.domain.entities import SpecKitDraftSuggestion, SuggestionStatus
from agenith.speckit.domain.errors import (
    ContextAlreadySubmitted,
    ContextNotFound,
    SuggestionNotFound,
)
from agenith.speckit.infrastructure.repository import SpecKitRepository


def decide_draft_suggestion(
    db: DbSession, project_id: uuid.UUID, suggestion_id: uuid.UUID, accept: bool
) -> SpecKitDraftSuggestion:
    repo = SpecKitRepository(db)
    suggestion = repo.get_suggestion_by_id(suggestion_id)
    if suggestion is None:
        raise SuggestionNotFound(str(suggestion_id))

    context = repo.get_context_by_id(suggestion.context_id)
    if context is None or context.project_id != project_id:
        raise ContextNotFound(str(suggestion.context_id))

    if accept:
        if context.submitted_for_export:
            raise ContextAlreadySubmitted(str(context.id))
        amended = f"{context.content_snapshot}\n\n## Accepted Draft Suggestion\n\n{suggestion.suggested_content}"
        repo.amend_context_content(context.id, amended)
        return repo.set_suggestion_status(suggestion_id, SuggestionStatus.ACCEPTED)

    return repo.set_suggestion_status(suggestion_id, SuggestionStatus.DECLINED)
