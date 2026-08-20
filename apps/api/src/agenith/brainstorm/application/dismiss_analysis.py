"""Dismiss a whole proposal: every pending entry resolves to rejected (feature 029, US2)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import AnalysisStatus, EntryResolution
from agenith.brainstorm.domain.errors import AnalysisNotApplicable, AnalysisNotFound
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def dismiss_analysis(
    db: DbSession, actor_user_id: uuid.UUID, project_id: uuid.UUID, analysis_id: uuid.UUID
):
    repo = BrainstormRepository(db)
    analysis = repo.get_analysis_by_id(analysis_id)
    if analysis is None or analysis.project_id != project_id:
        raise AnalysisNotFound()
    if analysis.status != AnalysisStatus.PROPOSED:
        raise AnalysisNotApplicable()

    for entry in repo.list_analysis_entries(analysis_id):
        if entry.resolution == EntryResolution.PENDING:
            repo.resolve_entry(entry.id, EntryResolution.REJECTED)
    updated = repo.set_analysis_status(analysis_id, AnalysisStatus.DISMISSED, applied_by=actor_user_id)
    db.commit()
    return updated
