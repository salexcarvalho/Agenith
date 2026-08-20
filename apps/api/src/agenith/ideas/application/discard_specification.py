"""Discard a draft specification (feature 030, US2). Draft-only; terminal."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.entities import SpecificationStatus, SpecificationVersion
from agenith.ideas.domain.errors import SpecificationNotDraft, SpecificationNotFound
from agenith.ideas.infrastructure.repository import IdeaRepository, IdeaSpecificationRepository


def discard_specification(
    db: DbSession, project_id: uuid.UUID, idea_id: uuid.UUID, spec_id: uuid.UUID
) -> SpecificationVersion:
    idea = IdeaRepository(db).get_idea_by_id(idea_id)
    spec_repo = IdeaSpecificationRepository(db)
    spec = spec_repo.get_by_id(spec_id)
    if idea is None or idea.project_id != project_id or spec is None or spec.idea_id != idea_id:
        raise SpecificationNotFound()
    if spec.status != SpecificationStatus.DRAFT:
        raise SpecificationNotDraft()
    updated = spec_repo.set_status(spec_id, SpecificationStatus.DISCARDED)
    assert updated is not None
    db.commit()
    return updated
