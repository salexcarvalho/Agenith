"""Edit one section of a draft specification (feature 030, US2, FR-006/FR-009).

Draft-only, last-write-wins; no run, no version bump. Immutability of current/superseded
versions is the rule that keeps approved bridges honest.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.entities import (
    SPECIFICATION_SECTION_KEYS,
    SpecificationStatus,
    SpecificationVersion,
)
from agenith.ideas.domain.errors import (
    SpecificationImmutable,
    SpecificationNotFound,
    UnknownSpecificationSection,
)
from agenith.ideas.infrastructure.repository import IdeaRepository, IdeaSpecificationRepository


def edit_specification_section(
    db: DbSession,
    project_id: uuid.UUID,
    idea_id: uuid.UUID,
    spec_id: uuid.UUID,
    section_key: str,
    content: str,
) -> SpecificationVersion:
    if section_key not in SPECIFICATION_SECTION_KEYS:
        raise UnknownSpecificationSection(section_key)

    idea = IdeaRepository(db).get_idea_by_id(idea_id)
    spec_repo = IdeaSpecificationRepository(db)
    spec = spec_repo.get_by_id(spec_id)
    if idea is None or idea.project_id != project_id or spec is None or spec.idea_id != idea_id:
        raise SpecificationNotFound()
    if spec.status != SpecificationStatus.DRAFT:
        raise SpecificationImmutable()

    updated = spec_repo.update_section(spec_id, section_key, content)
    assert updated is not None
    db.commit()
    return updated
