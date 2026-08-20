"""Ideas API routes (feature 006).

All endpoints require a valid session plus a capability check against 004's extended
capability matrix. Unauthorized requests get 404 (non-enumeration, FR-017) — including
when the caller has Project membership but lacks the specific capability, per
contracts/ideas-api.md's stricter-than-004 discipline for this feature. The sole
exception is comment edit/delete, where a non-author gets 403 (they already know the
comment exists; only authorship is being enforced).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agenith.ai.domain.errors import ProviderCallFailed
from agenith.ideas.application.add_comment import add_comment as add_comment_service
from agenith.ideas.application.approve_specification import approve_specification
from agenith.ideas.application.create_idea import create_idea as create_idea_service
from agenith.ideas.application.delete_comment import delete_comment as delete_comment_service
from agenith.ideas.application.discard_specification import discard_specification
from agenith.ideas.application.draft_specification import draft_specification
from agenith.ideas.application.edit_comment import edit_comment as edit_comment_service
from agenith.ideas.application.edit_specification import edit_specification_section
from agenith.ideas.application.get_activity_history import get_activity_history
from agenith.ideas.application.transition_idea import transition_idea as transition_idea_service
from agenith.ideas.application.update_idea import IdeaStateImmutable
from agenith.ideas.application.update_idea import update_idea as update_idea_service
from agenith.ideas.domain.entities import Idea, IdeaState
from agenith.ideas.domain.errors import (
    CommentNotFound,
    ConcurrentTransitionConflict,
    DraftGenerationRunning,
    IdeaNotApproved,
    IdeaNotFound,
    IdeaTitleInvalid,
    InvalidSpecificationOutput,
    InvalidTransition,
    NoModelConfiguredForIdea,
    NotCommentAuthor,
    SpecificationImmutable,
    SpecificationNotDraft,
    SpecificationNotFound,
    TerminalStateImmutable,
    UnknownSpecificationSection,
)
from agenith.ideas.infrastructure.repository import IdeaRepository, IdeaSpecificationRepository
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository

router = APIRouter(tags=["ideas"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str = "forbidden") -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _invalid_transition(from_state: str, to_state: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={"error": {"code": "invalid_transition", "from_state": from_state, "to_state": to_state}},
    )


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: UUID, project_id: UUID, capability: Capability
) -> None:
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _not_found()


def _get_idea_or_404(repo: IdeaRepository, idea_id: UUID) -> Idea:
    idea = repo.get_idea_by_id(idea_id)
    if idea is None:
        raise _not_found()
    return idea


# ---------------------------------------------------------------------------
# Create / list / read / update (US1)
# ---------------------------------------------------------------------------


class CreateIdeaRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    tags: list[str] | None = None


class IdeaResponse(BaseModel):
    id: UUID
    project_id: UUID
    title: str
    description: str | None
    tags: list[str]
    state: str
    created_by: UUID
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def from_entity(idea: Idea) -> IdeaResponse:
        return IdeaResponse(
            id=idea.id,
            project_id=idea.project_id,
            title=idea.title,
            description=idea.description,
            tags=idea.tags,
            state=idea.state.value,
            created_by=idea.created_by,
            created_at=idea.created_at,
            updated_at=idea.updated_at,
        )


class IdeaListItem(BaseModel):
    id: UUID
    title: str
    state: str
    tags: list[str]
    created_by: UUID
    created_at: datetime


class IdeaListResponse(BaseModel):
    ideas: list[IdeaListItem]


@router.post("/projects/{project_id}/ideas", status_code=status.HTTP_201_CREATED)
def create_idea_route(
    project_id: UUID,
    body: CreateIdeaRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> IdeaResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.IDEA_CREATE)

    try:
        idea = create_idea_service(
            db=db,
            actor_user_id=session.user_id,
            project_id=project_id,
            title=body.title,
            description=body.description,
            tags=body.tags,
        )
    except IdeaTitleInvalid as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from None

    return IdeaResponse.from_entity(idea)


@router.get("/projects/{project_id}/ideas")
def list_project_ideas_route(
    project_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> IdeaListResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    ideas = IdeaRepository(db).list_ideas_for_project(project_id)
    return IdeaListResponse(
        ideas=[
            IdeaListItem(
                id=idea.id,
                title=idea.title,
                state=idea.state.value,
                tags=idea.tags,
                created_by=idea.created_by,
                created_at=idea.created_at,
            )
            for idea in ideas
        ]
    )


@router.get("/ideas/{idea_id}")
def get_idea_route(
    idea_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> IdeaResponse:
    idea = _get_idea_or_404(IdeaRepository(db), idea_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, idea.project_id) is None:
        raise _not_found()

    return IdeaResponse.from_entity(idea)


class UpdateIdeaRequest(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    tags: list[str] | None = None


@router.patch("/ideas/{idea_id}")
def update_idea_route(
    idea_id: UUID,
    body: UpdateIdeaRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> IdeaResponse:
    idea = _get_idea_or_404(IdeaRepository(db), idea_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, idea.project_id, Capability.IDEA_EDIT)

    body_fields = body.model_fields_set
    try:
        updated = update_idea_service(
            db=db,
            idea_id=idea_id,
            title=body.title,
            description=body.description,
            tags=body.tags,
            tags_provided="tags" in body_fields,
        )
    except IdeaTitleInvalid as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from None
    except IdeaStateImmutable:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "idea_state_immutable_fields"}},
        ) from None
    except IdeaNotFound:
        raise _not_found() from None

    return IdeaResponse.from_entity(updated)


# ---------------------------------------------------------------------------
# Lifecycle transitions (US2)
# ---------------------------------------------------------------------------


class TransitionIdeaRequest(BaseModel):
    to_state: IdeaState
    rationale: str | None = None


class TransitionIdeaResponse(BaseModel):
    id: UUID
    state: str


@router.post("/ideas/{idea_id}/transition")
def transition_idea_route(
    idea_id: UUID,
    body: TransitionIdeaRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> TransitionIdeaResponse:
    idea = _get_idea_or_404(IdeaRepository(db), idea_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, idea.project_id, Capability.IDEA_TRANSITION
    )

    from_state = idea.state.value
    try:
        updated = transition_idea_service(
            db=db,
            actor_user_id=session.user_id,
            idea_id=idea_id,
            to_state=body.to_state,
            rationale=body.rationale,
        )
    except (InvalidTransition, TerminalStateImmutable, ConcurrentTransitionConflict):
        raise _invalid_transition(from_state, body.to_state.value) from None
    except IdeaNotFound:
        raise _not_found() from None

    return TransitionIdeaResponse(id=updated.id, state=updated.state.value)


# ---------------------------------------------------------------------------
# Comments (US3)
# ---------------------------------------------------------------------------


class AddCommentRequest(BaseModel):
    body: str = Field(..., min_length=1)


class CommentResponse(BaseModel):
    id: UUID
    idea_id: UUID
    author_user_id: UUID
    body: str
    created_at: datetime
    edited_at: datetime | None = None
    deleted_at: datetime | None = None


@router.post("/ideas/{idea_id}/comments", status_code=status.HTTP_201_CREATED)
def add_comment_route(
    idea_id: UUID,
    body: AddCommentRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CommentResponse:
    idea = _get_idea_or_404(IdeaRepository(db), idea_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, idea.project_id, Capability.IDEA_COMMENT)

    try:
        comment = add_comment_service(
            db=db, actor_user_id=session.user_id, idea_id=idea_id, body=body.body
        )
    except IdeaNotFound:
        raise _not_found() from None

    return CommentResponse(
        id=comment.id,
        idea_id=comment.idea_id,
        author_user_id=comment.author_user_id,
        body=comment.body,
        created_at=comment.created_at,
    )


class EditCommentRequest(BaseModel):
    body: str = Field(..., min_length=1)


@router.patch("/ideas/{idea_id}/comments/{comment_id}")
def edit_comment_route(
    idea_id: UUID,
    comment_id: UUID,
    body: EditCommentRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CommentResponse:
    idea = _get_idea_or_404(IdeaRepository(db), idea_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, idea.project_id) is None:
        raise _not_found()

    try:
        comment = edit_comment_service(
            db=db, actor_user_id=session.user_id, comment_id=comment_id, body=body.body
        )
    except CommentNotFound:
        raise _not_found() from None
    except NotCommentAuthor:
        raise _forbidden() from None

    return CommentResponse(
        id=comment.id,
        idea_id=comment.idea_id,
        author_user_id=comment.author_user_id,
        body=comment.body,
        created_at=comment.created_at,
        edited_at=comment.edited_at,
        deleted_at=comment.deleted_at,
    )


class DeleteCommentResponse(BaseModel):
    status: str = "deleted"


@router.delete("/ideas/{idea_id}/comments/{comment_id}")
def delete_comment_route(
    idea_id: UUID,
    comment_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> DeleteCommentResponse:
    idea = _get_idea_or_404(IdeaRepository(db), idea_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, idea.project_id) is None:
        raise _not_found()

    try:
        delete_comment_service(db=db, actor_user_id=session.user_id, comment_id=comment_id)
    except CommentNotFound:
        raise _not_found() from None
    except NotCommentAuthor:
        raise _forbidden() from None

    return DeleteCommentResponse()


# ---------------------------------------------------------------------------
# Activity history (US3)
# ---------------------------------------------------------------------------


class ActivityEventResponse(BaseModel):
    type: str
    actor_user_id: UUID
    timestamp: datetime
    data: dict


class ActivityHistoryResponse(BaseModel):
    events: list[ActivityEventResponse]


@router.get("/ideas/{idea_id}/activity")
def get_activity_route(
    idea_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ActivityHistoryResponse:
    idea = _get_idea_or_404(IdeaRepository(db), idea_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, idea.project_id) is None:
        raise _not_found()

    events = get_activity_history(db=db, idea_id=idea_id)
    return ActivityHistoryResponse(
        events=[
            ActivityEventResponse(
                type=e.type, actor_user_id=e.actor_user_id, timestamp=e.timestamp, data=e.data
            )
            for e in events
        ]
    )


# --- Idea specifications (feature 030) ---


class SpecificationResponse(BaseModel):
    id: UUID
    idea_id: UUID
    version: int
    status: str
    sections: dict[str, str]
    source_run_id: UUID | None
    approval_request_id: UUID | None
    created_by: UUID
    approved_by: UUID | None
    created_at: datetime
    updated_at: datetime
    approved_at: datetime | None


def _specification_response(spec) -> SpecificationResponse:
    return SpecificationResponse(
        id=spec.id, idea_id=spec.idea_id, version=spec.version, status=spec.status,
        sections=spec.sections, source_run_id=spec.source_run_id,
        approval_request_id=spec.approval_request_id, created_by=spec.created_by,
        approved_by=spec.approved_by, created_at=spec.created_at,
        updated_at=spec.updated_at, approved_at=spec.approved_at,
    )


def _spec_conflict(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": code}})


@router.post(
    "/projects/{project_id}/ideas/{idea_id}/specifications", status_code=status.HTTP_201_CREATED
)
def draft_specification_route(
    project_id: UUID,
    idea_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
) -> SpecificationResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.IDEA_EDIT)
    try:
        spec = draft_specification(
            db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, project_id, idea_id
        )
    except IdeaNotFound:
        raise _not_found() from None
    except IdeaNotApproved as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "idea_not_approved", "state": exc.state}},
        ) from None
    except DraftGenerationRunning:
        raise _spec_conflict("draft_generation_running") from None
    except NoModelConfiguredForIdea:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "no_model_configured"}},
        ) from None
    except InvalidSpecificationOutput:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "invalid_model_output"}},
        ) from None
    except ProviderCallFailed:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "provider_call_failed"}},
        ) from None
    return _specification_response(spec)


@router.get("/projects/{project_id}/ideas/{idea_id}/specifications")
def list_specifications_route(
    project_id: UUID,
    idea_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> list[SpecificationResponse]:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()
    idea = IdeaRepository(db).get_idea_by_id(idea_id)
    if idea is None or idea.project_id != project_id:
        raise _not_found()
    specs = IdeaSpecificationRepository(db).list_for_idea(idea_id)
    return [_specification_response(s) for s in specs]


@router.get("/projects/{project_id}/ideas/{idea_id}/specifications/current")
def get_current_specification_route(
    project_id: UUID,
    idea_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> SpecificationResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()
    idea = IdeaRepository(db).get_idea_by_id(idea_id)
    if idea is None or idea.project_id != project_id:
        raise _not_found()
    spec = IdeaSpecificationRepository(db).get_current(idea_id)
    if spec is None:
        raise _not_found()
    return _specification_response(spec)


class EditSectionRequest(BaseModel):
    content: str = Field(..., min_length=1)


@router.patch(
    "/projects/{project_id}/ideas/{idea_id}/specifications/{spec_id}/sections/{section_key}"
)
def edit_specification_section_route(
    project_id: UUID,
    idea_id: UUID,
    spec_id: UUID,
    section_key: str,
    body: EditSectionRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> SpecificationResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.IDEA_EDIT)
    try:
        spec = edit_specification_section(db, project_id, idea_id, spec_id, section_key, body.content)
    except UnknownSpecificationSection:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "unknown_section"}},
        ) from None
    except SpecificationNotFound:
        raise _not_found() from None
    except SpecificationImmutable:
        raise _spec_conflict("specification_immutable") from None
    return _specification_response(spec)


@router.post("/projects/{project_id}/ideas/{idea_id}/specifications/{spec_id}/approve")
def approve_specification_route(
    project_id: UUID,
    idea_id: UUID,
    spec_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
):
    membership_repo = MembershipRepository(db)
    # FR-017 discipline from 029: capability is required at approve time.
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.IDEA_TRANSITION)
    try:
        result = approve_specification(db, session.user_id, project_id, idea_id, spec_id, settings)
    except SpecificationNotFound:
        raise _not_found() from None
    except SpecificationNotDraft:
        raise _spec_conflict("specification_not_draft") from None
    except IdeaNotApproved as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "idea_not_approved", "state": exc.state}},
        ) from None

    if result.blocked_approval_request_id is not None:
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content={"approval_request_id": str(result.blocked_approval_request_id)},
        )
    assert result.specification is not None
    return _specification_response(result.specification)


@router.post("/projects/{project_id}/ideas/{idea_id}/specifications/{spec_id}/discard")
def discard_specification_route(
    project_id: UUID,
    idea_id: UUID,
    spec_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> SpecificationResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.IDEA_EDIT)
    try:
        spec = discard_specification(db, project_id, idea_id, spec_id)
    except SpecificationNotFound:
        raise _not_found() from None
    except SpecificationNotDraft:
        raise _spec_conflict("specification_not_draft") from None
    return _specification_response(spec)
