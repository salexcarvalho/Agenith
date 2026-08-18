"""Create a new BrainstormLane (feature 028)."""

from __future__ import annotations

import uuid

from agenith.brainstorm.domain.entities import BrainstormLane
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def create_lane(
    db,
    *,
    canvas_id: uuid.UUID,
    name: str,
    created_by: uuid.UUID,
) -> BrainstormLane:
    """Create a new lane on the given canvas.

    The initial `position` is computed as a fractional rank between the
    last lane's position and None (i.e. after the last lane). If there
    are no lanes yet, `rank_between(None, None)` produces a valid start
    rank.
    """
    from agenith.tasks.domain.ordering import rank_between

    repo = BrainstormRepository(db)

    lanes = repo.list_lanes_for_canvas(canvas_id)
    if lanes:
        last_position = lanes[-1].position
        position = rank_between(last_position, None)
    else:
        position = rank_between(None, None)

    lane = repo.create_lane(
        canvas_id=canvas_id,
        name=name,
        position=position,
        created_by=created_by,
    )
    return lane