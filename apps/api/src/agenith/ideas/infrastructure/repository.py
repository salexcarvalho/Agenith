"""Idea repository (CRUD, lifecycle transitions, comments, activity history)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import update
from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.entities import (
    Idea,
    IdeaComment,
    IdeaState,
    IdeaTransition,
    IdeaValidationArtifact,
)
from agenith.ideas.infrastructure.models import (
    IdeaCommentModel,
    IdeaModel,
    IdeaTransitionModel,
    IdeaValidationArtifactModel,
)


class IdeaRepository:
    """Repository for Idea, IdeaTransition, IdeaComment, IdeaValidationArtifact persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    # Idea

    def create_idea(
        self,
        id: uuid.UUID,
        project_id: uuid.UUID,
        title: str,
        description: str | None,
        tags: list[str] | None,
        created_by: uuid.UUID,
    ) -> Idea:
        now = datetime.now(UTC)
        model = IdeaModel(
            id=id,
            project_id=project_id,
            title=title,
            description=description,
            tags=tags,
            state=IdeaState.DRAFT,
            created_by=created_by,
            created_at=now,
            updated_at=now,
        )
        self.db.add(model)
        self.db.flush()
        return self._idea_model_to_entity(model)

    def get_idea_by_id(self, idea_id: uuid.UUID) -> Idea | None:
        model = self.db.query(IdeaModel).filter_by(id=idea_id).first()
        return self._idea_model_to_entity(model) if model is not None else None

    def list_ideas_for_project(self, project_id: uuid.UUID) -> list[Idea]:
        models = (
            self.db.query(IdeaModel)
            .filter(IdeaModel.project_id == project_id)
            .order_by(IdeaModel.created_at.asc())
            .all()
        )
        return [self._idea_model_to_entity(model) for model in models]

    def update_idea_fields(
        self,
        idea_id: uuid.UUID,
        title: str | None = None,
        description: str | None = None,
        tags: list[str] | None = None,
        tags_provided: bool = False,
    ) -> Idea | None:
        model = self.db.query(IdeaModel).filter_by(id=idea_id).first()
        if model is None:
            return None
        if title is not None:
            model.title = title
        if description is not None:
            model.description = description
        if tags_provided:
            model.tags = tags
        model.updated_at = datetime.now(UTC)
        self.db.flush()
        return self._idea_model_to_entity(model)

    def transition_with_optimistic_lock(
        self,
        idea_id: uuid.UUID,
        expected_from_state: IdeaState,
        to_state: IdeaState,
        actor_user_id: uuid.UUID,
        rationale: str | None,
    ) -> Idea | None:
        """Atomically move an Idea to `to_state` iff it is still in `expected_from_state`.

        Uses a conditional `UPDATE ... WHERE state = :expected` (FR-012). Returns the
        updated Idea on success, or None if zero rows matched (a concurrent transition
        already changed the state) — the caller distinguishes this from "not found" by
        having already confirmed the Idea exists.
        """
        now = datetime.now(UTC)
        result = self.db.execute(
            update(IdeaModel)
            .where(IdeaModel.id == idea_id, IdeaModel.state == expected_from_state)
            .values(state=to_state, updated_at=now)
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            return None

        transition = IdeaTransitionModel(
            id=uuid.uuid4(),
            idea_id=idea_id,
            from_state=expected_from_state,
            to_state=to_state,
            actor_user_id=actor_user_id,
            rationale=rationale,
            created_at=now,
        )
        self.db.add(transition)
        self.db.flush()

        model = self.db.query(IdeaModel).filter_by(id=idea_id).first()
        assert model is not None
        return self._idea_model_to_entity(model)

    def create_transition_direct(
        self,
        idea_id: uuid.UUID,
        from_state: IdeaState,
        to_state: IdeaState,
        actor_user_id: uuid.UUID | None,
        rationale: str | None = None,
    ) -> IdeaTransition:
        """Insert an IdeaTransition row directly (bypassing the application layer).

        Used only to prove `actor_user_id` is a NOT NULL DB constraint (T026), never by
        real application code.
        """
        model = IdeaTransitionModel(
            id=uuid.uuid4(),
            idea_id=idea_id,
            from_state=from_state,
            to_state=to_state,
            actor_user_id=actor_user_id,
            rationale=rationale,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.flush()
        return self._transition_model_to_entity(model)

    def list_transitions_for_idea(self, idea_id: uuid.UUID) -> list[IdeaTransition]:
        models = (
            self.db.query(IdeaTransitionModel)
            .filter(IdeaTransitionModel.idea_id == idea_id)
            .order_by(IdeaTransitionModel.created_at.asc())
            .all()
        )
        return [self._transition_model_to_entity(model) for model in models]

    # Comments

    def add_comment(
        self, id: uuid.UUID, idea_id: uuid.UUID, author_user_id: uuid.UUID, body: str
    ) -> IdeaComment:
        model = IdeaCommentModel(
            id=id,
            idea_id=idea_id,
            author_user_id=author_user_id,
            body=body,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.flush()
        return self._comment_model_to_entity(model)

    def get_comment_by_id(self, comment_id: uuid.UUID) -> IdeaComment | None:
        model = self.db.query(IdeaCommentModel).filter_by(id=comment_id).first()
        return self._comment_model_to_entity(model) if model is not None else None

    def edit_comment(self, comment_id: uuid.UUID, body: str) -> IdeaComment | None:
        model = self.db.query(IdeaCommentModel).filter_by(id=comment_id).first()
        if model is None:
            return None
        model.body = body
        model.edited_at = datetime.now(UTC)
        self.db.flush()
        return self._comment_model_to_entity(model)

    def delete_comment(self, comment_id: uuid.UUID) -> IdeaComment | None:
        model = self.db.query(IdeaCommentModel).filter_by(id=comment_id).first()
        if model is None:
            return None
        model.deleted_at = datetime.now(UTC)
        self.db.flush()
        return self._comment_model_to_entity(model)

    def list_comments_for_idea(self, idea_id: uuid.UUID) -> list[IdeaComment]:
        models = (
            self.db.query(IdeaCommentModel)
            .filter(IdeaCommentModel.idea_id == idea_id)
            .order_by(IdeaCommentModel.created_at.asc())
            .all()
        )
        return [self._comment_model_to_entity(model) for model in models]

    # Validation artifacts (inert, FR-015 — no create method: this feature never writes rows)

    def list_validation_artifacts_for_idea(self, idea_id: uuid.UUID) -> list[IdeaValidationArtifact]:
        models = (
            self.db.query(IdeaValidationArtifactModel)
            .filter(IdeaValidationArtifactModel.idea_id == idea_id)
            .all()
        )
        return [
            IdeaValidationArtifact(id=m.id, idea_id=m.idea_id, created_at=m.created_at)
            for m in models
        ]

    # Entity converters

    @staticmethod
    def _idea_model_to_entity(model: IdeaModel) -> Idea:
        return Idea(
            id=model.id,
            project_id=model.project_id,
            title=model.title,
            description=model.description,
            tags=list(model.tags) if model.tags else [],
            state=model.state,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _transition_model_to_entity(model: IdeaTransitionModel) -> IdeaTransition:
        return IdeaTransition(
            id=model.id,
            idea_id=model.idea_id,
            from_state=model.from_state,
            to_state=model.to_state,
            actor_user_id=model.actor_user_id,
            rationale=model.rationale,
            created_at=model.created_at,
        )

    @staticmethod
    def _comment_model_to_entity(model: IdeaCommentModel) -> IdeaComment:
        return IdeaComment(
            id=model.id,
            idea_id=model.idea_id,
            author_user_id=model.author_user_id,
            body=model.body,
            created_at=model.created_at,
            edited_at=model.edited_at,
            deleted_at=model.deleted_at,
        )
