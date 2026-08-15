"""Create Board application service (feature 007, US1, T023).

Capability (`board:create`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.boards.domain.entities import Board, Column
from agenith.boards.domain.errors import BoardNameInvalid
from agenith.boards.infrastructure.repository import BoardRepository

MAX_NAME_LENGTH = 200


def create_board(
    db: DbSession, actor_user_id: uuid.UUID, project_id: uuid.UUID, name: str
) -> tuple[Board, list[Column]]:
    """Create a Board with the default 5-column template (FR-001).

    Raises:
        BoardNameInvalid: If name is empty or exceeds MAX_NAME_LENGTH.
    """
    if not name or len(name.strip()) == 0 or len(name) > MAX_NAME_LENGTH:
        raise BoardNameInvalid(f"Board name must be 1-{MAX_NAME_LENGTH} characters")

    return BoardRepository(db).create_board_with_default_columns(
        id=uuid.uuid4(), project_id=project_id, name=name, created_by=actor_user_id
    )
