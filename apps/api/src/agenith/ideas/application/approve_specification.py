"""Approve a draft into the Idea's current Specification (feature 030, US2).

Ordering (FR-007/FR-008, research D3/D5): one 013 INTERNAL_WRITE policy check before any
write — blocked stores the approval_request_id and changes nothing (poll-on-read
re-drive, the 015/016/029 pattern). On success, one transaction: idea must still be
APPROVED (006's state machine is the gate), previous current version superseded, draft
becomes current with approver recorded, Idea transitions APPROVED → PLANNED attributed
to the approving human.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.domain.entities import PolicyCheckOutcome, RequestStatus, RiskClass
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.config import Settings
from agenith.ideas.application.transition_idea import transition_idea
from agenith.ideas.domain.entities import IdeaState, SpecificationStatus, SpecificationVersion
from agenith.ideas.domain.errors import (
    IdeaNotApproved,
    SpecificationNotDraft,
    SpecificationNotFound,
)
from agenith.ideas.infrastructure.repository import IdeaRepository, IdeaSpecificationRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


@dataclass(frozen=True)
class ApproveResult:
    specification: SpecificationVersion | None
    blocked_approval_request_id: uuid.UUID | None = None


def approve_specification(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    idea_id: uuid.UUID,
    spec_id: uuid.UUID,
    settings: Settings,
) -> ApproveResult:
    idea_repo = IdeaRepository(db)
    spec_repo = IdeaSpecificationRepository(db)

    idea = idea_repo.get_idea_by_id(idea_id)
    spec = spec_repo.get_by_id(spec_id)
    if idea is None or idea.project_id != project_id or spec is None or spec.idea_id != idea_id:
        raise SpecificationNotFound()
    if spec.status != SpecificationStatus.DRAFT:
        raise SpecificationNotDraft()
    if idea.state != IdeaState.APPROVED:
        raise IdeaNotApproved(idea.state.value)

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    prior_request_id = spec.approval_request_id
    approved_already = False
    if prior_request_id is not None:
        prior = ApprovalRepository(db).get_request_by_id(prior_request_id)
        approved_already = prior is not None and prior.status == RequestStatus.APPROVED

    if not approved_already:
        outcome, request_id = check_policy(
            db,
            RiskClass.INTERNAL_WRITE,
            project_id,
            actor_user_id,
            {"kind": "idea_specification_approve", "specification_id": str(spec_id)},
            workspace.id,
            workspace.organization_id,
            settings=settings,
        )
        if outcome == PolicyCheckOutcome.BLOCKED_PENDING_APPROVAL:
            spec_repo.set_status(spec_id, SpecificationStatus.DRAFT, approval_request_id=request_id)
            db.commit()
            return ApproveResult(specification=None, blocked_approval_request_id=request_id)
        if outcome == PolicyCheckOutcome.BLOCKED_UNCONDITIONALLY:
            raise SpecificationNotDraft()

    # Single transaction: supersede → current → idea PLANNED via 006's state machine.
    spec_repo.supersede_current(idea_id)
    current = spec_repo.set_status(spec_id, SpecificationStatus.CURRENT, approved_by=actor_user_id)
    assert current is not None
    transition_idea(db, actor_user_id, idea_id, IdeaState.PLANNED, rationale="Specification approved")
    db.commit()
    return ApproveResult(specification=spec_repo.get_by_id(spec_id))
