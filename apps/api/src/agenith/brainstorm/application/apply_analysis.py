"""Apply a reviewed proposal as the human's own action (feature 029, US2).

Ordering (spec FR-009/FR-010/FR-011/FR-012, research D4):

1. One 013 policy check (INTERNAL_WRITE) for the whole apply, before any write. A
   blocked outcome stores the approval_request_id on the analysis and writes nothing;
   once the request is approved, calling apply again re-drives the same path
   (poll-on-read, the 015/016 pattern).
2. Accepted entries materialize through 028's own services — create_lane / assign_card_lane
   — with the applying user as the recorded actor. A group whose name matches an existing
   lane case-insensitively reuses it (FR-011).
3. A card deleted since the analysis is marked `skipped` and reported; the rest of the
   apply is unaffected (FR-012).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.domain.entities import PolicyCheckOutcome, RequestStatus, RiskClass
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.brainstorm.application.assign_card_lane import assign_card_lane
from agenith.brainstorm.application.create_lane import create_lane
from agenith.brainstorm.domain.entities import AnalysisStatus, EntryResolution
from agenith.brainstorm.domain.errors import AnalysisNotApplicable, AnalysisNotFound
from agenith.brainstorm.infrastructure.repository import BrainstormRepository
from agenith.config import Settings
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


@dataclass(frozen=True)
class ApplyResult:
    analysis_id: uuid.UUID
    blocked_approval_request_id: uuid.UUID | None = None
    applied: list[uuid.UUID] = field(default_factory=list)
    rejected: list[uuid.UUID] = field(default_factory=list)
    skipped: list[uuid.UUID] = field(default_factory=list)


def apply_analysis(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    analysis_id: uuid.UUID,
    resolutions: dict[uuid.UUID, str] | None,
    settings: Settings,
) -> ApplyResult:
    """`resolutions` maps entry_id -> "accepted"|"rejected"; None accepts every pending entry."""
    repo = BrainstormRepository(db)
    analysis = repo.get_analysis_by_id(analysis_id)
    if analysis is None or analysis.project_id != project_id:
        raise AnalysisNotFound()
    if analysis.status != AnalysisStatus.PROPOSED:
        raise AnalysisNotApplicable()

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    # FR-010: one policy check for the whole apply, before any write. If a prior apply was
    # blocked and that request is now approved, proceed under it instead of opening another.
    prior_request_id = analysis.approval_request_id
    if prior_request_id is not None:
        prior = ApprovalRepository(db).get_request_by_id(prior_request_id)
        approved_already = prior is not None and prior.status == RequestStatus.APPROVED
    else:
        approved_already = False

    if not approved_already:
        outcome, request_id = check_policy(
            db,
            RiskClass.INTERNAL_WRITE,
            project_id,
            actor_user_id,
            {"kind": "brainstorm_analysis_apply", "analysis_id": str(analysis_id)},
            workspace.id,
            workspace.organization_id,
            settings=settings,
        )
        if outcome == PolicyCheckOutcome.BLOCKED_PENDING_APPROVAL:
            repo.set_analysis_status(analysis_id, AnalysisStatus.PROPOSED, approval_request_id=request_id)
            db.commit()
            return ApplyResult(analysis_id=analysis_id, blocked_approval_request_id=request_id)
        if outcome == PolicyCheckOutcome.BLOCKED_UNCONDITIONALLY:
            raise AnalysisNotApplicable()

    groups = repo.list_analysis_groups(analysis_id)
    entries = repo.list_analysis_entries(analysis_id)
    lanes_by_name = {lane.name.casefold(): lane for lane in repo.list_lanes_for_canvas(analysis.canvas_id)}

    result_applied: list[uuid.UUID] = []
    result_rejected: list[uuid.UUID] = []
    result_skipped: list[uuid.UUID] = []

    for group in groups:
        group_entries = [e for e in entries if e.group_id == group.id and e.resolution == EntryResolution.PENDING]
        decided = [
            (e, (resolutions or {}).get(e.id, EntryResolution.ACCEPTED if resolutions is None else None))
            for e in group_entries
        ]
        accepted = [e for e, r in decided if r == EntryResolution.ACCEPTED]
        rejected = [e for e, r in decided if r == EntryResolution.REJECTED]

        lane_id = group.lane_id
        if accepted and lane_id is None:
            existing = lanes_by_name.get(group.name.casefold())
            if existing is not None:
                lane_id = existing.id  # FR-011: reuse, never duplicate
            else:
                lane = create_lane(db, canvas_id=analysis.canvas_id, name=group.name, created_by=actor_user_id)
                lanes_by_name[lane.name.casefold()] = lane
                lane_id = lane.id
            repo.set_group_lane(group.id, lane_id)

        for entry in accepted:
            if repo.get_card_by_id(entry.card_id) is None:
                repo.resolve_entry(entry.id, EntryResolution.SKIPPED)
                result_skipped.append(entry.id)
                continue
            assign_card_lane(db, card_id=entry.card_id, lane_id=lane_id)
            repo.resolve_entry(entry.id, EntryResolution.ACCEPTED)
            result_applied.append(entry.id)

        for entry in rejected:
            repo.resolve_entry(entry.id, EntryResolution.REJECTED)
            result_rejected.append(entry.id)

    remaining = [e for e in repo.list_analysis_entries(analysis_id) if e.resolution == EntryResolution.PENDING]
    if not remaining and (result_applied or result_skipped):
        repo.set_analysis_status(analysis_id, AnalysisStatus.APPLIED, applied_by=actor_user_id)
    elif not remaining and not result_applied:
        repo.set_analysis_status(analysis_id, AnalysisStatus.DISMISSED, applied_by=actor_user_id)
    # partial apply keeps status `proposed` so the reviewer can finish later

    db.commit()
    return ApplyResult(
        analysis_id=analysis_id,
        applied=result_applied,
        rejected=result_rejected,
        skipped=result_skipped,
    )
