"""Repository for BrainstormCanvas/Card/Edge/Lane persistence (feature 009 + 028)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import (
    BrainstormCanvas,
    BrainstormCard,
    BrainstormEdge,
    BrainstormLane,
)
from agenith.brainstorm.infrastructure.models import (
    BrainstormCanvasModel,
    BrainstormCardModel,
    BrainstormEdgeModel,
    BrainstormLaneModel,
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

    # Lane

    def create_lane(
        self,
        canvas_id: uuid.UUID,
        name: str,
        position: str,
        created_by: uuid.UUID,
    ) -> BrainstormLane:
        now = datetime.now(UTC)
        model = BrainstormLaneModel(
            id=uuid.uuid4(),
            canvas_id=canvas_id,
            name=name,
            position=position,
            created_by=created_by,
            created_at=now,
            updated_at=now,
        )
        self.db.add(model)
        self.db.flush()
        return self._lane_model_to_entity(model)

    def get_lane_by_id(self, lane_id: uuid.UUID) -> BrainstormLane | None:
        model = self.db.query(BrainstormLaneModel).filter_by(id=lane_id).first()
        return self._lane_model_to_entity(model) if model is not None else None

    def list_lanes_for_canvas(self, canvas_id: uuid.UUID) -> list[BrainstormLane]:
        models = (
            self.db.query(BrainstormLaneModel)
            .filter(BrainstormLaneModel.canvas_id == canvas_id)
            .order_by(BrainstormLaneModel.position.asc())
            .all()
        )
        return [self._lane_model_to_entity(m) for m in models]

    def count_cards_in_lane(self, lane_id: uuid.UUID) -> int:
        return self.db.execute(
            select(func.count()).select_from(BrainstormCardModel).where(BrainstormCardModel.lane_id == lane_id)
        ).scalar_one()

    def update_lane_fields(
        self,
        lane_id: uuid.UUID,
        name: str | None = None,
        position: str | None = None,
    ) -> BrainstormLane | None:
        model = self.db.query(BrainstormLaneModel).filter_by(id=lane_id).first()
        if model is None:
            return None
        if name is not None:
            model.name = name
        if position is not None:
            model.position = position
        self.db.flush()
        return self._lane_model_to_entity(model)

    def delete_lane(self, lane_id: uuid.UUID) -> None:
        model = self.db.query(BrainstormLaneModel).filter_by(id=lane_id).first()
        if model is not None:
            self.db.delete(model)
            self.db.flush()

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
            lane_id=model.lane_id,
        )

    @staticmethod
    def _lane_model_to_entity(model: BrainstormLaneModel) -> BrainstormLane:
        return BrainstormLane(
            id=model.id,
            canvas_id=model.canvas_id,
            name=model.name,
            position=model.position,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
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
