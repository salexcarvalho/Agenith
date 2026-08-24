"""Approval Engine API routes (feature 013).

Paths reflect the actual `main.py` router-registration convention (no `/api/` prefix — same
correction made by every contract from 009 onward vs. its originally-drafted paths).

404 (non-enumerating) when the caller has no access at the given scope at all; 403 when access is
established but the specific capability/eligibility is missing (mirrors 009-012's established
authorization-error precedent).
"""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.cancel_request import cancel_request
from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.application.decide_request import decide_request
from agenith.approvals.application.get_policy import get_policy
from agenith.approvals.application.set_policy import set_policy
from agenith.approvals.domain.entities import (
    AutonomyLevel,
    DecisionType,
    RiskClass,
    ScopeType,
)
from agenith.approvals.domain.errors import (
    NotEligibleApprover,
    NotRequestInitiator,
    PolicyFloorViolation,
    RationaleRequired,
    RequestNotPending,
    SelfApprovalRejected,
)
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.config import Settings
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(tags=["approvals"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _require_scope_membership_role(
    membership_repo: MembershipRepository, user_id: uuid.UUID, scope_type: str, scope_id: uuid.UUID
) -> str:
    """Returns the caller's role string at the given scope, or raises 404 if no access."""
    membership: object | None
    if scope_type == "project":
        membership = membership_repo.get_project_membership(user_id, scope_id)
    elif scope_type == "workspace":
        membership = membership_repo.get_workspace_membership(user_id, scope_id)
    elif scope_type == "organization":
        membership = membership_repo.get_organization_membership(user_id, scope_id)
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "invalid_scope_type"}}
        )
    if membership is None:
        raise _not_found()
    return membership.role  # type: ignore[attr-defined,union-attr]  # ProjectMembership|WorkspaceMembership|OrganizationMembership all define `role`


def _require_scope_capability(
    membership_repo: MembershipRepository, user_id: uuid.UUID, scope_type: str, scope_id: uuid.UUID
) -> None:
    role = _require_scope_membership_role(membership_repo, user_id, scope_type, scope_id)
    if not has_capability(scope_type, role, Capability.APPROVAL_POLICY_MANAGE):
        raise _forbidden("approval_policy_manage_forbidden")


class SetPolicyRequest(BaseModel):
    autonomy_level: str


class PolicyResponse(BaseModel):
    risk_class: str
    autonomy_level: str
    is_default: bool = False


@router.put("/{scope_type}/{scope_id}/approvals/policy/{risk_class}")
def set_policy_route(
    scope_type: str,
    scope_id: uuid.UUID,
    risk_class: str,
    body: SetPolicyRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> PolicyResponse:
    membership_repo = MembershipRepository(db)
    _require_scope_capability(membership_repo, session.user_id, scope_type, scope_id)

    try:
        policy = set_policy(
            db,
            session.user_id,
            ScopeType(scope_type),
            scope_id,
            RiskClass(risk_class),
            AutonomyLevel(body.autonomy_level),
        )
    except PolicyFloorViolation:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "policy_floor_violation"}}
        ) from None
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "invalid_risk_class_or_level"}}
        ) from None

    return PolicyResponse(risk_class=policy.risk_class.value, autonomy_level=policy.autonomy_level.value)


@router.get("/{scope_type}/{scope_id}/approvals/policy")
def get_policy_route(
    scope_type: str,
    scope_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[PolicyResponse]:
    membership_repo = MembershipRepository(db)
    _require_scope_membership_role(membership_repo, session.user_id, scope_type, scope_id)

    views = get_policy(db, ScopeType(scope_type), scope_id)
    return [
        PolicyResponse(risk_class=v.risk_class.value, autonomy_level=v.autonomy_level.value, is_default=v.is_default)
        for v in views
    ]


class CheckPolicyRequest(BaseModel):
    risk_class: str
    project_id: uuid.UUID
    actor_id: uuid.UUID
    action_context: dict = {}


class CheckPolicyResponse(BaseModel):
    outcome: str
    request_id: uuid.UUID | None


@router.post("/internal/approvals/check")
def check_policy_route(
    body: CheckPolicyRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> CheckPolicyResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, body.project_id) is None:
        raise _not_found()

    project = ProjectRepository(db).get_by_id(body.project_id)
    if project is None:
        raise _not_found()
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    if workspace is None:
        raise _not_found()

    try:
        risk_class = RiskClass(body.risk_class)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "invalid_risk_class"}}
        ) from None

    outcome, request_id = check_policy(
        db,
        risk_class,
        body.project_id,
        body.actor_id,
        body.action_context,
        project.workspace_id,
        workspace.organization_id,
        settings,
    )
    return CheckPolicyResponse(outcome=outcome.value, request_id=request_id)


class RequestSummaryResponse(BaseModel):
    id: uuid.UUID
    risk_class: str
    status: str
    initiating_actor_id: uuid.UUID
    created_at: datetime


@router.get("/projects/{project_id}/approvals/requests")
def list_requests_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[RequestSummaryResponse]:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    repo = ApprovalRepository(db)
    return [
        RequestSummaryResponse(
            id=r.id, risk_class=r.risk_class.value, status=r.status.value,
            initiating_actor_id=r.initiating_actor_id, created_at=r.created_at,
        )
        for r in repo.list_requests_for_project(project_id)
    ]


class DecisionResponse(BaseModel):
    approver_id: uuid.UUID
    decision: str
    rationale: str
    created_at: datetime


class RequestDetailResponse(BaseModel):
    id: uuid.UUID
    risk_class: str
    action_context: dict
    initiating_actor_id: uuid.UUID
    status: str
    decisions: list[DecisionResponse]


@router.get("/projects/{project_id}/approvals/requests/{request_id}")
def get_request_route(
    project_id: uuid.UUID,
    request_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> RequestDetailResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    repo = ApprovalRepository(db)
    request = repo.get_request_by_id(request_id)
    if request is None or request.project_id != project_id:
        raise _not_found()

    decisions = repo.list_decisions_for_request(request_id)
    return RequestDetailResponse(
        id=request.id,
        risk_class=request.risk_class.value,
        action_context=request.action_context,
        initiating_actor_id=request.initiating_actor_id,
        status=request.status.value,
        decisions=[
            DecisionResponse(approver_id=d.approver_id, decision=d.decision.value, rationale=d.rationale, created_at=d.created_at)
            for d in decisions
        ],
    )


class DecideRequestBody(BaseModel):
    decision: str
    rationale: str


def _has_tenancy_relation(membership_repo: MembershipRepository, db: DbSession, user_id: uuid.UUID, project_id: uuid.UUID) -> bool:
    """True if the caller has ANY membership in this Project's tenancy chain (Project, its
    Workspace, or that Workspace's Organization) — not just an explicit ProjectMembership row.

    A decision's eligible approver may be an escalated Workspace OWNER/ADMIN or Organization OWNER
    (FR-007) who holds no ProjectMembership at all — the 404 non-enumeration gate must still let
    them reach the eligibility check rather than being indistinguishable from a total stranger.
    """
    if membership_repo.get_project_membership(user_id, project_id) is not None:
        return True
    project = ProjectRepository(db).get_by_id(project_id)
    if project is None:
        return False
    if membership_repo.get_workspace_membership(user_id, project.workspace_id) is not None:
        return True
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    if workspace is None:
        return False
    return membership_repo.get_organization_membership(user_id, workspace.organization_id) is not None


@router.post("/projects/{project_id}/approvals/requests/{request_id}/decisions", status_code=status.HTTP_201_CREATED)
def decide_request_route(
    project_id: uuid.UUID,
    request_id: uuid.UUID,
    body: DecideRequestBody,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> DecisionResponse:
    membership_repo = MembershipRepository(db)
    if not _has_tenancy_relation(membership_repo, db, session.user_id, project_id):
        raise _not_found()

    repo = ApprovalRepository(db)
    request = repo.get_request_by_id(request_id)
    if request is None or request.project_id != project_id:
        raise _not_found()

    try:
        decision = decide_request(db, session.user_id, request_id, DecisionType(body.decision), body.rationale)
    except RequestNotPending:
        raise _forbidden("request_not_pending") from None
    except RationaleRequired:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "rationale_required"}}
        ) from None
    except SelfApprovalRejected:
        raise _forbidden("self_approval_rejected") from None
    except NotEligibleApprover:
        raise _forbidden("not_eligible_approver") from None

    return DecisionResponse(
        approver_id=decision.approver_id, decision=decision.decision.value, rationale=decision.rationale, created_at=decision.created_at
    )


class RequestStatusResponse(BaseModel):
    id: uuid.UUID
    status: str


@router.post("/projects/{project_id}/approvals/requests/{request_id}/cancel")
def cancel_request_route(
    project_id: uuid.UUID,
    request_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> RequestStatusResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    repo = ApprovalRepository(db)
    request = repo.get_request_by_id(request_id)
    if request is None or request.project_id != project_id:
        raise _not_found()

    try:
        updated = cancel_request(db, session.user_id, request_id)
    except NotRequestInitiator:
        raise _forbidden("not_request_initiator") from None
    except RequestNotPending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "request_already_terminal"}}
        ) from None

    return RequestStatusResponse(id=updated.id, status=updated.status.value)
