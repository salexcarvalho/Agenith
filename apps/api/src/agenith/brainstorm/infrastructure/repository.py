"""Repository for BrainstormCanvas/Card/Edge/Lane persistence (feature 009 + 028)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import (
    AnalysisEntry,
    AnalysisGroup,
    BoardAnalysis,
    BrainstormCanvas,
    BrainstormCard,
    BrainstormEdge,
    BrainstormLane,
)
from agenith.brainstorm.infrastructure.models import (
    BrainstormAnalysisEntryModel,
    BrainstormAnalysisGroupModel,
    BrainstormAnalysisModel,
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

    # --- Board analyses (feature 029) ---

    def create_analysis(
        self,
        project_id: uuid.UUID,
        canvas_id: uuid.UUID,
        run_id: uuid.UUID,
        triggered_by: uuid.UUID,
        status: str,
    ) -> BoardAnalysis:
        model = BrainstormAnalysisModel(
            project_id=project_id, canvas_id=canvas_id, run_id=run_id,
            status=status, triggered_by=triggered_by,
        )
        self.db.add(model)
        self.db.flush()
        return self._analysis_model_to_entity(model)

    def add_analysis_group(
        self, analysis_id: uuid.UUID, name: str, position: str
    ) -> AnalysisGroup:
        model = BrainstormAnalysisGroupModel(analysis_id=analysis_id, name=name, position=position)
        self.db.add(model)
        self.db.flush()
        return self._analysis_group_model_to_entity(model)

    def add_analysis_entry(
        self, analysis_id: uuid.UUID, group_id: uuid.UUID, card_id: uuid.UUID, justification: str
    ) -> AnalysisEntry:
        model = BrainstormAnalysisEntryModel(
            analysis_id=analysis_id, group_id=group_id, card_id=card_id,
            justification=justification, resolution="pending",
        )
        self.db.add(model)
        self.db.flush()
        return self._analysis_entry_model_to_entity(model)

    def get_analysis_by_id(self, analysis_id: uuid.UUID) -> BoardAnalysis | None:
        model = self.db.get(BrainstormAnalysisModel, analysis_id)
        return self._analysis_model_to_entity(model) if model else None

    def get_current_analysis(self, project_id: uuid.UUID) -> BoardAnalysis | None:
        """The single applicable proposal, if any (FR-019)."""
        model = self.db.scalars(
            select(BrainstormAnalysisModel)
            .where(
                BrainstormAnalysisModel.project_id == project_id,
                BrainstormAnalysisModel.status == "proposed",
            )
        ).first()
        return self._analysis_model_to_entity(model) if model else None

    def get_running_analysis(self, project_id: uuid.UUID) -> BoardAnalysis | None:
        model = self.db.scalars(
            select(BrainstormAnalysisModel)
            .where(
                BrainstormAnalysisModel.project_id == project_id,
                BrainstormAnalysisModel.status == "running",
            )
        ).first()
        return self._analysis_model_to_entity(model) if model else None

    def list_analysis_groups(self, analysis_id: uuid.UUID) -> list[AnalysisGroup]:
        models = self.db.scalars(
            select(BrainstormAnalysisGroupModel)
            .where(BrainstormAnalysisGroupModel.analysis_id == analysis_id)
            .order_by(BrainstormAnalysisGroupModel.position)
        ).all()
        return [self._analysis_group_model_to_entity(m) for m in models]

    def list_analysis_entries(self, analysis_id: uuid.UUID) -> list[AnalysisEntry]:
        models = self.db.scalars(
            select(BrainstormAnalysisEntryModel)
            .where(BrainstormAnalysisEntryModel.analysis_id == analysis_id)
        ).all()
        return [self._analysis_entry_model_to_entity(m) for m in models]

    def set_analysis_status(
        self,
        analysis_id: uuid.UUID,
        status: str,
        applied_by: uuid.UUID | None = None,
        approval_request_id: uuid.UUID | None = None,
    ) -> BoardAnalysis | None:
        model = self.db.get(BrainstormAnalysisModel, analysis_id)
        if model is None:
            return None
        model.status = status
        if applied_by is not None:
            model.applied_by = applied_by
        if approval_request_id is not None:
            model.approval_request_id = approval_request_id
        self.db.flush()
        return self._analysis_model_to_entity(model)

    def supersede_current(self, project_id: uuid.UUID) -> None:
        """Flip any `proposed` analysis to `superseded` (FR-019) before a new one lands."""
        current = self.db.scalars(
            select(BrainstormAnalysisModel).where(
                BrainstormAnalysisModel.project_id == project_id,
                BrainstormAnalysisModel.status == "proposed",
            )
        ).first()
        if current is not None:
            current.status = "superseded"
            self.db.flush()

    def rename_analysis_group(self, group_id: uuid.UUID, name: str) -> AnalysisGroup | None:
        model = self.db.get(BrainstormAnalysisGroupModel, group_id)
        if model is None:
            return None
        model.name = name
        self.db.flush()
        return self._analysis_group_model_to_entity(model)

    def set_group_lane(self, group_id: uuid.UUID, lane_id: uuid.UUID) -> None:
        model = self.db.get(BrainstormAnalysisGroupModel, group_id)
        if model is not None:
            model.lane_id = lane_id
            self.db.flush()

    def resolve_entry(self, entry_id: uuid.UUID, resolution: str) -> AnalysisEntry | None:
        model = self.db.get(BrainstormAnalysisEntryModel, entry_id)
        if model is None:
            return None
        model.resolution = resolution
        model.resolved_at = datetime.now(UTC)
        self.db.flush()
        return self._analysis_entry_model_to_entity(model)

    @staticmethod
    def _analysis_model_to_entity(model: BrainstormAnalysisModel) -> BoardAnalysis:
        return BoardAnalysis(
            id=model.id, project_id=model.project_id, canvas_id=model.canvas_id,
            run_id=model.run_id, status=model.status, triggered_by=model.triggered_by,
            applied_by=model.applied_by, approval_request_id=model.approval_request_id,
            created_at=model.created_at, updated_at=model.updated_at,
        )

    @staticmethod
    def _analysis_group_model_to_entity(model: BrainstormAnalysisGroupModel) -> AnalysisGroup:
        return AnalysisGroup(
            id=model.id, analysis_id=model.analysis_id, name=model.name,
            position=model.position, lane_id=model.lane_id,
        )

    @staticmethod
    def _analysis_entry_model_to_entity(model: BrainstormAnalysisEntryModel) -> AnalysisEntry:
        return AnalysisEntry(
            id=model.id, analysis_id=model.analysis_id, group_id=model.group_id,
            card_id=model.card_id, justification=model.justification,
            resolution=model.resolution, resolved_at=model.resolved_at,
        )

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
