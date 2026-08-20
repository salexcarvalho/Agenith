"""Read and shape a board analysis for review; rename groups pre-apply (feature 029).

Reading never mutates; renaming is allowed only while the analysis is `proposed`
(FR-005 — the reviewer edits names before applying, never after materialization).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import (
    AnalysisEntry,
    AnalysisGroup,
    AnalysisStatus,
    BoardAnalysis,
)
from agenith.brainstorm.domain.errors import AnalysisNotApplicable, AnalysisNotFound
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


@dataclass(frozen=True)
class AnalysisView:
    analysis: BoardAnalysis
    groups: list[AnalysisGroup]
    entries_by_group: dict[uuid.UUID, list[AnalysisEntry]]


def _view(repo: BrainstormRepository, analysis: BoardAnalysis) -> AnalysisView:
    groups = repo.list_analysis_groups(analysis.id)
    entries = repo.list_analysis_entries(analysis.id)
    by_group: dict[uuid.UUID, list[AnalysisEntry]] = {g.id: [] for g in groups}
    for entry in entries:
        by_group.setdefault(entry.group_id, []).append(entry)
    return AnalysisView(analysis=analysis, groups=groups, entries_by_group=by_group)


def get_current_analysis(db: DbSession, project_id: uuid.UUID) -> AnalysisView:
    repo = BrainstormRepository(db)
    analysis = repo.get_current_analysis(project_id)
    if analysis is None:
        raise AnalysisNotFound()
    return _view(repo, analysis)


def get_analysis(db: DbSession, project_id: uuid.UUID, analysis_id: uuid.UUID) -> AnalysisView:
    repo = BrainstormRepository(db)
    analysis = repo.get_analysis_by_id(analysis_id)
    if analysis is None or analysis.project_id != project_id:
        raise AnalysisNotFound()
    return _view(repo, analysis)


def rename_group(
    db: DbSession, project_id: uuid.UUID, analysis_id: uuid.UUID, group_id: uuid.UUID, name: str
) -> AnalysisGroup:
    repo = BrainstormRepository(db)
    analysis = repo.get_analysis_by_id(analysis_id)
    if analysis is None or analysis.project_id != project_id:
        raise AnalysisNotFound()
    if analysis.status != AnalysisStatus.PROPOSED:
        raise AnalysisNotApplicable()
    if not any(g.id == group_id for g in repo.list_analysis_groups(analysis_id)):
        raise AnalysisNotFound()
    group = repo.rename_analysis_group(group_id, name)
    assert group is not None
    db.commit()
    return group
