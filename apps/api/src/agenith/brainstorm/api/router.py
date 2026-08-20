"""Brainstorm canvas API routes (feature 009).

All endpoints require a valid session plus a capability check against 004's extended
capability matrix (`brainstorm:view`, `brainstorm:card:create`, `brainstorm:card:edit`,
`brainstorm:card:delete`, `brainstorm:edge:manage`). Unauthorized requests get 404
(non-enumeration, contracts/brainstorm-api.md), consistent with 006/007/008's stricter-
than-004 discipline — including when the caller has Project membership but lacks the
specific capability.

Route paths omit the contract doc's literal "/api" prefix — every other feature's router
(002-008) mounts directly under the module path with no global API prefix (verified via
`app.include_router(...)` in main.py), so "/api" in the contract text is treated as a
documentation inconsistency rather than an intentional deviation from established
convention, mirroring how each prior feature's router matched the actual mounting
pattern over a literal contract quirk when the two conflicted.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agenith.ai.domain.errors import ProviderCallFailed
from agenith.brainstorm.application.apply_analysis import apply_analysis
from agenith.brainstorm.application.assign_card_lane import (
    assign_card_lane as assign_card_lane_service,
)
from agenith.brainstorm.application.create_card import (
    create_card_existing_idea,
    create_card_new_idea,
)
from agenith.brainstorm.application.create_edge import create_edge as create_edge_service
from agenith.brainstorm.application.create_lane import create_lane as create_lane_service
from agenith.brainstorm.application.delete_lane import delete_lane as delete_lane_service
from agenith.brainstorm.application.dismiss_analysis import dismiss_analysis
from agenith.brainstorm.application.get_or_create_canvas import get_or_create_canvas
from agenith.brainstorm.application.list_cards_filtered import list_cards_filtered
from agenith.brainstorm.application.move_card import move_card as move_card_service
from agenith.brainstorm.application.remove_card import remove_card as remove_card_service
from agenith.brainstorm.application.remove_edge import remove_edge as remove_edge_service
from agenith.brainstorm.application.rename_lane import rename_lane as rename_lane_service
from agenith.brainstorm.application.review_analysis import (
    AnalysisView,
    get_analysis,
    get_current_analysis,
    rename_group,
)
from agenith.brainstorm.application.trigger_analysis import trigger_analysis
from agenith.brainstorm.domain.errors import (
    AnalysisNotApplicable,
    AnalysisNotFound,
    AnalysisRunning,
    BoardEmpty,
    BoardTooLarge,
    CanvasNotFound,
    CardNotFound,
    CrossProjectEdge,
    CrossProjectIdeaLink,
    EdgeNotFound,
    InvalidModelOutput,
    LaneHasCards,
    NoModelConfigured,
    SelfEdge,
)
from agenith.brainstorm.infrastructure.repository import BrainstormRepository
from agenith.ideas.domain.entities import IdeaState
from agenith.ideas.domain.errors import IdeaTitleInvalid
from agenith.ideas.infrastructure.repository import IdeaRepository
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository

router = APIRouter(tags=["brainstorm"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _bad_request(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": code}})


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: UUID, project_id: UUID, capability: Capability
) -> None:
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _not_found()


# ---------------------------------------------------------------------------
# Response models
# ---------------------------------------------------------------------------


class CardResponse(BaseModel):
    id: UUID
    idea_id: UUID
    idea_title: str
    idea_state: str
    position_x: float
    position_y: float
    lane_id: UUID | None = None
    ai_validation_ref: UUID | None
    updated_at: datetime


class EdgeResponse(BaseModel):
    id: UUID
    from_card_id: UUID
    to_card_id: UUID


class CanvasResponse(BaseModel):
    canvas_id: UUID
    lanes: list[_LaneResponse]
    cards: list[CardResponse]
    edges: list[EdgeResponse]


class _LaneResponse(BaseModel):
    id: UUID
    canvas_id: UUID
    name: str
    position: str


# ---------------------------------------------------------------------------
# Cards (US1)
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------


class NewIdeaRef(BaseModel):
    mode: str = Field(..., pattern="^new$")
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    tags: list[str] | None = None


class ExistingIdeaRef(BaseModel):
    mode: str = Field(..., pattern="^existing$")
    idea_id: UUID


class CreateCardRequest(BaseModel):
    position_x: float
    position_y: float
    idea: NewIdeaRef | ExistingIdeaRef


def _card_to_response(db, card) -> CardResponse:
    idea = IdeaRepository(db).get_idea_by_id(card.idea_id)
    assert idea is not None
    return CardResponse(
        id=card.id,
        idea_id=card.idea_id,
        idea_title=idea.title,
        idea_state=idea.state.value,
        position_x=card.position_x,
        position_y=card.position_y,
        lane_id=card.lane_id,
        ai_validation_ref=card.ai_validation_ref,
        updated_at=card.updated_at,
    )


@router.post("/projects/{project_id}/brainstorm/cards", status_code=status.HTTP_201_CREATED)
def create_card_route(
    project_id: UUID,
    body: CreateCardRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CardResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_CREATE
    )

    canvas = get_or_create_canvas(db, project_id)

    try:
        if body.idea.mode == "new":
            assert isinstance(body.idea, NewIdeaRef)
            card = create_card_new_idea(
                db=db,
                actor_user_id=session.user_id,
                canvas_id=canvas.id,
                position_x=body.position_x,
                position_y=body.position_y,
                title=body.idea.title,
                description=body.idea.description,
                tags=body.idea.tags,
            )
        else:
            assert isinstance(body.idea, ExistingIdeaRef)
            card = create_card_existing_idea(
                db=db,
                actor_user_id=session.user_id,
                canvas_id=canvas.id,
                position_x=body.position_x,
                position_y=body.position_y,
                idea_id=body.idea.idea_id,
            )
    except CrossProjectIdeaLink:
        raise _bad_request("cross_project_idea_link") from None
    except IdeaTitleInvalid as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from None
    except CanvasNotFound:
        raise _not_found() from None

    return _card_to_response(db, card)


class MoveCardRequest(BaseModel):
    position_x: float
    position_y: float
    updated_at: datetime | None = None


@router.patch("/projects/{project_id}/brainstorm/cards/{card_id}")
def move_card_route(
    project_id: UUID,
    card_id: UUID,
    body: MoveCardRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CardResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_EDIT)

    canvas = get_or_create_canvas(db, project_id)
    card = BrainstormRepository(db).get_card_by_id(card_id)
    if card is None or card.canvas_id != canvas.id:
        raise _not_found()

    try:
        updated = move_card_service(db, card_id, body.position_x, body.position_y)
    except CardNotFound:
        raise _not_found() from None

    return _card_to_response(db, updated)


class DeleteResponse(BaseModel):
    status: str = "deleted"


@router.delete("/projects/{project_id}/brainstorm/cards/{card_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_card_route(
    project_id: UUID,
    card_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_DELETE
    )

    canvas = get_or_create_canvas(db, project_id)
    card = BrainstormRepository(db).get_card_by_id(card_id)
    if card is None or card.canvas_id != canvas.id:
        raise _not_found()

    try:
        remove_card_service(db, card_id)
    except CardNotFound:
        raise _not_found() from None


# ---------------------------------------------------------------------------
# Lanes (US1/US2)
# ---------------------------------------------------------------------------


class CreateLaneRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)


class UpdateLaneRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    position: str | None = None


@router.post("/projects/{project_id}/brainstorm/lanes", status_code=status.HTTP_201_CREATED)
def create_lane_route(
    project_id: UUID,
    body: CreateLaneRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> _LaneResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_EDGE_MANAGE)

    canvas = get_or_create_canvas(db, project_id)
    lane = create_lane_service(
        db=db,
        canvas_id=canvas.id,
        name=body.name,
        created_by=session.user_id,
    )
    return _LaneResponse(
        id=lane.id,
        canvas_id=lane.canvas_id,
        name=lane.name,
        position=lane.position,
    )


@router.patch("/projects/{project_id}/brainstorm/lanes/{lane_id}")
def rename_lane_route(
    project_id: UUID,
    lane_id: UUID,
    body: UpdateLaneRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> _LaneResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_EDGE_MANAGE)

    canvas = get_or_create_canvas(db, project_id)
    repo = BrainstormRepository(db)
    lane = repo.get_lane_by_id(lane_id)
    if lane is None or lane.canvas_id != canvas.id:
        raise _not_found()

    updated = rename_lane_service(
        db=db,
        lane_id=lane_id,
        name=body.name,
        position=body.position,
    )
    return _LaneResponse(
        id=updated.id,
        canvas_id=updated.canvas_id,
        name=updated.name,
        position=updated.position,
    )


@router.delete("/projects/{project_id}/brainstorm/lanes/{lane_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_lane_route(
    project_id: UUID,
    lane_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_EDGE_MANAGE)

    canvas = get_or_create_canvas(db, project_id)
    repo = BrainstormRepository(db)
    lane = repo.get_lane_by_id(lane_id)
    if lane is None or lane.canvas_id != canvas.id:
        raise _not_found()

    try:
        delete_lane_service(db=db, lane_id=lane_id)
    except LaneHasCards as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "lane_has_cards", "card_count": e.card_count}},
        ) from None


# ---------------------------------------------------------------------------
# Card-to-lane assignment (US1)
# ---------------------------------------------------------------------------


class AssignCardLaneRequest(BaseModel):
    lane_id: UUID | None = None


@router.patch("/projects/{project_id}/brainstorm/cards/{card_id}/lane")
def assign_card_lane_route(
    project_id: UUID,
    card_id: UUID,
    body: AssignCardLaneRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CardResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_EDIT)

    canvas = get_or_create_canvas(db, project_id)
    repo = BrainstormRepository(db)
    card = repo.get_card_by_id(card_id)
    if card is None or card.canvas_id != canvas.id:
        raise _not_found()

    try:
        assign_card_lane_service(
            db=db,
            card_id=card_id,
            lane_id=body.lane_id,
        )
    except ValueError:
        raise _not_found() from None

    updated = repo.get_card_by_id(card_id)
    assert updated is not None
    return _card_to_response(db, updated)


# ---------------------------------------------------------------------------
# Canvas (US1/US3) — additive lanes field
# ---------------------------------------------------------------------------

@router.get("/projects/{project_id}/brainstorm/canvas")
def get_canvas_route(
    project_id: UUID,
    idea_state: IdeaState | None = Query(default=None),
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CanvasResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_VIEW)

    canvas = get_or_create_canvas(db, project_id)
    cards = list_cards_filtered(db, canvas.id, idea_state_filter=idea_state)
    lanes = BrainstormRepository(db).list_lanes_for_canvas(canvas.id)
    edges = BrainstormRepository(db).list_edges(canvas.id)

    return CanvasResponse(
        canvas_id=canvas.id,
        lanes=[
            _LaneResponse(
                id=lane.id,
                canvas_id=lane.canvas_id,
                name=lane.name,
                position=lane.position,
            )
            for lane in lanes
        ],
        cards=[
            CardResponse(
                id=c.card.id,
                idea_id=c.card.idea_id,
                idea_title=c.idea_title,
                idea_state=c.idea_state.value,
                position_x=c.card.position_x,
                position_y=c.card.position_y,
                lane_id=c.card.lane_id,
                ai_validation_ref=c.card.ai_validation_ref,
                updated_at=c.card.updated_at,
            )
            for c in cards
        ],
        edges=[EdgeResponse(id=e.id, from_card_id=e.from_card_id, to_card_id=e.to_card_id) for e in edges],
    )


class CreateEdgeRequest(BaseModel):
    from_card_id: UUID
    to_card_id: UUID


@router.post("/projects/{project_id}/brainstorm/edges", status_code=status.HTTP_201_CREATED)
def create_edge_route(
    project_id: UUID,
    body: CreateEdgeRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> EdgeResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.BRAINSTORM_EDGE_MANAGE
    )

    canvas = get_or_create_canvas(db, project_id)

    try:
        edge = create_edge_service(
            db=db,
            actor_user_id=session.user_id,
            canvas_id=canvas.id,
            from_card_id=body.from_card_id,
            to_card_id=body.to_card_id,
        )
    except SelfEdge:
        raise _bad_request("self_edge") from None
    except (CrossProjectEdge, CardNotFound):
        raise _bad_request("cross_project_edge") from None

    return EdgeResponse(id=edge.id, from_card_id=edge.from_card_id, to_card_id=edge.to_card_id)


@router.delete("/projects/{project_id}/brainstorm/edges/{edge_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_edge_route(
    project_id: UUID,
    edge_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.BRAINSTORM_EDGE_MANAGE
    )

    canvas = get_or_create_canvas(db, project_id)
    edge = BrainstormRepository(db).get_edge_by_id(edge_id)
    if edge is None or edge.canvas_id != canvas.id:
        raise _not_found()

    try:
        remove_edge_service(db, edge_id)
    except EdgeNotFound:
        raise _not_found() from None


# --- Board analysis (feature 029) ---


class AnalysisEntryResponse(BaseModel):
    id: UUID
    card_id: UUID
    justification: str
    resolution: str


class AnalysisGroupResponse(BaseModel):
    id: UUID
    name: str
    position: str
    lane_id: UUID | None
    entries: list[AnalysisEntryResponse]


class AnalysisResponse(BaseModel):
    id: UUID
    status: str
    run_id: UUID
    triggered_by: UUID
    applied_by: UUID | None
    approval_request_id: UUID | None
    created_at: datetime
    groups: list[AnalysisGroupResponse]


def _analysis_response(view: AnalysisView) -> AnalysisResponse:
    return AnalysisResponse(
        id=view.analysis.id,
        status=view.analysis.status,
        run_id=view.analysis.run_id,
        triggered_by=view.analysis.triggered_by,
        applied_by=view.analysis.applied_by,
        approval_request_id=view.analysis.approval_request_id,
        created_at=view.analysis.created_at,
        groups=[
            AnalysisGroupResponse(
                id=group.id,
                name=group.name,
                position=group.position,
                lane_id=group.lane_id,
                entries=[
                    AnalysisEntryResponse(
                        id=e.id, card_id=e.card_id, justification=e.justification, resolution=e.resolution
                    )
                    for e in view.entries_by_group.get(group.id, [])
                ],
            )
            for group in view.groups
        ],
    )


@router.post("/projects/{project_id}/brainstorm/analyses", status_code=status.HTTP_201_CREATED)
def trigger_analysis_route(
    project_id: UUID,
    session=Depends(get_current_session),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
) -> AnalysisResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_EDIT)
    try:
        analysis = trigger_analysis(db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, project_id)
    except BoardEmpty:
        raise _bad_request("board_empty") from None
    except BoardTooLarge:
        raise _bad_request("board_too_large") from None
    except AnalysisRunning:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "analysis_running"}}
        ) from None
    except NoModelConfigured:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "no_model_configured"}},
        ) from None
    except InvalidModelOutput:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail={"error": {"code": "invalid_model_output"}}
        ) from None
    except ProviderCallFailed:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail={"error": {"code": "provider_call_failed"}}
        ) from None
    view = get_analysis(db, project_id, analysis.id)
    return _analysis_response(view)


@router.get("/projects/{project_id}/brainstorm/analyses/current")
def get_current_analysis_route(
    project_id: UUID,
    session=Depends(get_current_session),
    db=Depends(get_db),
) -> AnalysisResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_VIEW)
    try:
        view = get_current_analysis(db, project_id)
    except AnalysisNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}}
        ) from None
    return _analysis_response(view)


@router.get("/projects/{project_id}/brainstorm/analyses/{analysis_id}")
def get_analysis_route(
    project_id: UUID,
    analysis_id: UUID,
    session=Depends(get_current_session),
    db=Depends(get_db),
) -> AnalysisResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_VIEW)
    try:
        view = get_analysis(db, project_id, analysis_id)
    except AnalysisNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}}
        ) from None
    return _analysis_response(view)


class RenameAnalysisGroupRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)


@router.patch("/projects/{project_id}/brainstorm/analyses/{analysis_id}/groups/{group_id}")
def rename_analysis_group_route(
    project_id: UUID,
    analysis_id: UUID,
    group_id: UUID,
    body: RenameAnalysisGroupRequest,
    session=Depends(get_current_session),
    db=Depends(get_db),
) -> AnalysisGroupResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_EDIT)
    try:
        group = rename_group(db, project_id, analysis_id, group_id, body.name)
    except AnalysisNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}}
        ) from None
    except AnalysisNotApplicable:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "analysis_not_applicable"}}
        ) from None
    return AnalysisGroupResponse(id=group.id, name=group.name, position=group.position, lane_id=group.lane_id, entries=[])


class ApplyAnalysisEntryDecision(BaseModel):
    entry_id: UUID
    resolution: str = Field(..., pattern="^(accepted|rejected)$")


class ApplyAnalysisRequest(BaseModel):
    entries: list[ApplyAnalysisEntryDecision] | None = None


class ApplyAnalysisResponse(BaseModel):
    applied: list[UUID]
    rejected: list[UUID]
    skipped: list[UUID]
    analysis: AnalysisResponse


class BlockedApplyResponse(BaseModel):
    approval_request_id: UUID


@router.post("/projects/{project_id}/brainstorm/analyses/{analysis_id}/apply")
def apply_analysis_route(
    project_id: UUID,
    analysis_id: UUID,
    body: ApplyAnalysisRequest | None = None,
    session=Depends(get_current_session),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
):
    membership_repo = MembershipRepository(db)
    # FR-017: capability is required at apply time, not merely at analysis time.
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_EDIT)

    resolutions = None
    if body is not None and body.entries is not None:
        resolutions = {d.entry_id: d.resolution for d in body.entries}

    try:
        result = apply_analysis(db, session.user_id, project_id, analysis_id, resolutions, settings)
    except AnalysisNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}}
        ) from None
    except AnalysisNotApplicable:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "analysis_not_applicable"}}
        ) from None

    if result.blocked_approval_request_id is not None:
        # 202: accepted for later — nothing was written (FR-010).
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content={"approval_request_id": str(result.blocked_approval_request_id)},
        )

    view = get_analysis(db, project_id, analysis_id)
    return ApplyAnalysisResponse(
        applied=result.applied, rejected=result.rejected, skipped=result.skipped,
        analysis=_analysis_response(view),
    )


@router.post("/projects/{project_id}/brainstorm/analyses/{analysis_id}/dismiss")
def dismiss_analysis_route(
    project_id: UUID,
    analysis_id: UUID,
    session=Depends(get_current_session),
    db=Depends(get_db),
) -> AnalysisResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BRAINSTORM_CARD_EDIT)
    try:
        dismiss_analysis(db, session.user_id, project_id, analysis_id)
    except AnalysisNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}}
        ) from None
    except AnalysisNotApplicable:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "analysis_not_applicable"}}
        ) from None
    view = get_analysis(db, project_id, analysis_id)
    return _analysis_response(view)
