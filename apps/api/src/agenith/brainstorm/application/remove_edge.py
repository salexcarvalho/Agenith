"""Remove an edge from the canvas (feature 009, US2, T036).

Capability (`brainstorm:edge:manage`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.errors import EdgeNotFound
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def remove_edge(db: DbSession, edge_id: uuid.UUID) -> None:
    """Raises EdgeNotFound if the edge does not exist."""
    if not BrainstormRepository(db).remove_edge(edge_id):
        raise EdgeNotFound(f"Edge {edge_id} not found")
