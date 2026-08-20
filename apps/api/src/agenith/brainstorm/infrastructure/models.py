from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, Numeric, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from agenith.db.base import Base


class BrainstormCanvasModel(Base):
    __tablename__ = "brainstorm_canvases"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (UniqueConstraint("project_id", name="uq_brainstorm_canvases_project_id"),)


class BrainstormLaneModel(Base):
    __tablename__ = "brainstorm_lanes"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canvas_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_canvases.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(nullable=False)
    position: Mapped[str] = mapped_column(nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_brainstorm_lanes_canvas_id", "canvas_id"),
        UniqueConstraint("canvas_id", "name", name="uq_brainstorm_lanes_canvas_id_name"),
    )


class BrainstormCardModel(Base):
    __tablename__ = "brainstorm_cards"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canvas_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_canvases.id"), nullable=False
    )
    idea_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ideas.id"), nullable=False
    )
    position_x: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False)
    position_y: Mapped[float] = mapped_column(Numeric(12, 4), nullable=False)
    created_by: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )
    ai_validation_ref: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    lane_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True),
        ForeignKey("brainstorm_lanes.id", ondelete="RESTRICT"),
        nullable=True,
    )

    __table_args__ = (Index("ix_brainstorm_cards_canvas_id", "canvas_id"), Index("ix_brainstorm_cards_lane_id", "lane_id"),)


class BrainstormEdgeModel(Base):
    __tablename__ = "brainstorm_edges"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canvas_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_canvases.id"), nullable=False
    )
    from_card_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_cards.id", ondelete="CASCADE"), nullable=False
    )
    to_card_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_cards.id", ondelete="CASCADE"), nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())

    __table_args__ = (Index("ix_brainstorm_edges_canvas_id", "canvas_id"),)


class BrainstormAnalysisModel(Base):
    """One AI analysis of a board (feature 029, data-model.md).

    The partial unique index is the enforcement point for FR-019 (at most one applicable
    proposal) and FR-020 (busy rejection): a concurrent second trigger loses the INSERT
    race instead of racing application code."""

    __tablename__ = "brainstorm_analyses"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False
    )
    canvas_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_canvases.id", ondelete="CASCADE"), nullable=False
    )
    run_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=False
    )
    status: Mapped[str] = mapped_column(nullable=False)
    triggered_by: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    applied_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_brainstorm_analyses_project_id", "project_id"),
        Index(
            "uq_brainstorm_analyses_one_applicable",
            "project_id",
            unique=True,
            postgresql_where=text("status IN ('running', 'proposed')"),
        ),
    )


class BrainstormAnalysisGroupModel(Base):
    __tablename__ = "brainstorm_analysis_groups"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_analyses.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(nullable=False)
    position: Mapped[str] = mapped_column(nullable=False)
    lane_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_lanes.id"), nullable=True
    )

    __table_args__ = (Index("ix_brainstorm_analysis_groups_analysis_id", "analysis_id"),)


class BrainstormAnalysisEntryModel(Base):
    __tablename__ = "brainstorm_analysis_entries"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_analyses.id", ondelete="CASCADE"), nullable=False
    )
    group_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("brainstorm_analysis_groups.id", ondelete="CASCADE"), nullable=False
    )
    # No FK cascade from cards: a deleted card must surface as `skipped` at apply time
    # (FR-012), not silently vanish from the proposal.
    card_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), nullable=False)
    justification: Mapped[str] = mapped_column(nullable=False)
    resolution: Mapped[str] = mapped_column(nullable=False, default="pending")
    resolved_at: Mapped[datetime | None] = mapped_column(nullable=True)

    __table_args__ = (
        Index("ix_brainstorm_analysis_entries_analysis_id", "analysis_id"),
        UniqueConstraint("analysis_id", "card_id", name="uq_brainstorm_analysis_entries_analysis_card"),
    )
