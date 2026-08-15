"""Repository for BrainstormCanvas/Card/Edge persistence (feature 009)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import update
from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import BrainstormCanvas, BrainstormCard, BrainstormEdge
from agenith.brainstorm.infrastructure.models import (
    BrainstormCanvasModel,
    BrainstormCardModel,
    BrainstormEdgeModel,
)


class BrainstormRepository:
    """Repository for BrainstormCanvas, BrainstormCard, BrainstormEdge persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    # Canvas

    def get_canvas_by_project(self, project_id: uuid.UUID) -> BrainstormCanvas | None:
        model = self.db.query(BrainstormCanvasModel).filter_by(project_id=project_id).first()
        return self._canvas_model_to_entity(model) if model is not None else None

    def create_canvas(self, project_id: uuid.UUID) -> BrainstormCanvas:
        now = datetime.now(UTC)
        model = BrainstormCanvasModel(
            id=uuid.uuid4(), project_id=project_id, created_at=now, updated_at=now
        )
        self.db.add(model)
        self.db.flush()
        return self._canvas_model_to_entity(model)

    def get_canvas_by_id(self, canvas_id: uuid.UUID) -> BrainstormCanvas | None:
        model = self.db.query(BrainstormCanvasModel).filter_by(id=canvas_id).first()
        return self._canvas_model_to_entity(model) if model is not None else None

    # Cards

    def create_card(
        self,
        id: uuid.UUID,
        canvas_id: uuid.UUID,
        idea_id: uuid.UUID,
        position_x: float,
        position_y: float,
        created_by: uuid.UUID,
    ) -> BrainstormCard:
        now = datetime.now(UTC)
        model = BrainstormCardModel(
            id=id,
            canvas_id=canvas_id,
            idea_id=idea_id,
            position_x=position_x,
            position_y=position_y,
            created_by=created_by,
            created_at=now,
            updated_at=now,
            ai_validation_ref=None,
        )
        self.db.add(model)
        self.db.flush()
        return self._card_model_to_entity(model)

    def get_card_by_id(self, card_id: uuid.UUID) -> BrainstormCard | None:
        model = self.db.query(BrainstormCardModel).filter_by(id=card_id).first()
        return self._card_model_to_entity(model) if model is not None else None

    def list_cards(self, canvas_id: uuid.UUID) -> list[BrainstormCard]:
        models = (
            self.db.query(BrainstormCardModel)
            .filter(BrainstormCardModel.canvas_id == canvas_id)
            .order_by(BrainstormCardModel.created_at.asc())
            .all()
        )
        return [self._card_model_to_entity(m) for m in models]

    def move_card(self, card_id: uuid.UUID, position_x: float, position_y: float) -> BrainstormCard | None:
        """Atomically overwrite a card's position (FR-009: accepted last-write-wins).

        A single UPDATE keyed only by `card_id` — no optimistic-lock precondition. Under
        concurrent writers, Postgres serializes the two UPDATEs via the row lock; whichever
        commits last is the value left standing, which is exactly the last-write-wins
        semantics FR-009 calls for (including the same-timestamp tie-break, resolved by the
        database's natural write ordering rather than application-level arbitration).
        """
        now = datetime.now(UTC)
        result = self.db.execute(
            update(BrainstormCardModel)
            .where(BrainstormCardModel.id == card_id)
            .values(position_x=position_x, position_y=position_y, updated_at=now)
        )
        if result.rowcount == 0:  # type: ignore[attr-defined]
            return None
        self.db.flush()
        return self.get_card_by_id(card_id)

    def remove_card(self, card_id: uuid.UUID) -> bool:
        """Delete a card. Edges referencing it cascade via the FK's ON DELETE CASCADE."""
        model = self.db.query(BrainstormCardModel).filter_by(id=card_id).first()
        if model is None:
            return False
        self.db.delete(model)
        self.db.flush()
        return True

    # Edges

    def create_edge(
        self, id: uuid.UUID, canvas_id: uuid.UUID, from_card_id: uuid.UUID, to_card_id: uuid.UUID, created_by: uuid.UUID
    ) -> BrainstormEdge:
        model = BrainstormEdgeModel(
            id=id,
            canvas_id=canvas_id,
            from_card_id=from_card_id,
            to_card_id=to_card_id,
            created_by=created_by,
            created_at=datetime.now(UTC),
        )
        self.db.add(model)
        self.db.flush()
        return self._edge_model_to_entity(model)

    def get_edge_by_id(self, edge_id: uuid.UUID) -> BrainstormEdge | None:
        model = self.db.query(BrainstormEdgeModel).filter_by(id=edge_id).first()
        return self._edge_model_to_entity(model) if model is not None else None

    def list_edges(self, canvas_id: uuid.UUID) -> list[BrainstormEdge]:
        models = (
            self.db.query(BrainstormEdgeModel)
            .filter(BrainstormEdgeModel.canvas_id == canvas_id)
            .order_by(BrainstormEdgeModel.created_at.asc())
            .all()
        )
        return [self._edge_model_to_entity(m) for m in models]

    def remove_edge(self, edge_id: uuid.UUID) -> bool:
        model = self.db.query(BrainstormEdgeModel).filter_by(id=edge_id).first()
        if model is None:
            return False
        self.db.delete(model)
        self.db.flush()
        return True

    # Entity converters

    @staticmethod
    def _canvas_model_to_entity(model: BrainstormCanvasModel) -> BrainstormCanvas:
        return BrainstormCanvas(
            id=model.id,
            project_id=model.project_id,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _card_model_to_entity(model: BrainstormCardModel) -> BrainstormCard:
        return BrainstormCard(
            id=model.id,
            canvas_id=model.canvas_id,
            idea_id=model.idea_id,
            position_x=float(model.position_x),
            position_y=float(model.position_y),
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
            ai_validation_ref=model.ai_validation_ref,
        )

    @staticmethod
    def _edge_model_to_entity(model: BrainstormEdgeModel) -> BrainstormEdge:
        return BrainstormEdge(
            id=model.id,
            canvas_id=model.canvas_id,
            from_card_id=model.from_card_id,
            to_card_id=model.to_card_id,
            created_by=model.created_by,
            created_at=model.created_at,
        )
