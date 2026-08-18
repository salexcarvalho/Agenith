"""Rename a BrainstormLane (or update its position) (feature 028)."""

from __future__ import annotations

import uuid

from agenith.brainstorm.domain.entities import BrainstormLane
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def rename_lane(
    db,
    *,
    lane_id: uuid.UUID,
    name: str | None = None,
    position: str | None = None,
) -> BrainstormLane:
    """Rename a lane and/or update its position.

    At least one of `name` or `position` must be provided.
    """
    repo = BrainstormRepository(db)
    lane = repo.update_lane_fields(lane_id=lane_id, name=name, position=position)
    if lane is None:
        raise ValueError(f"Lane {lane_id} not found")
    return lane