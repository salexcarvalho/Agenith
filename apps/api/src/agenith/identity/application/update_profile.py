"""Update User Profile use case (feature 023)."""

from __future__ import annotations

import uuid

from agenith.identity.domain.entities import UserProfile
from agenith.identity.domain.errors import InvalidDisplayName
from agenith.identity.infrastructure.repository import UserProfileRepository

MAX_DISPLAY_NAME_LENGTH = 100


class UpdateProfileUseCase:
    def __init__(self, profiles: UserProfileRepository) -> None:
        self._profiles = profiles

    def execute(self, user_id: uuid.UUID, display_name: str | None) -> UserProfile:
        """Update the display name. `None` clears it (falls back to email in the UI)."""
        if display_name is not None:
            trimmed = display_name.strip()
            if not trimmed or len(trimmed) > MAX_DISPLAY_NAME_LENGTH:
                raise InvalidDisplayName()
            display_name = trimmed

        return self._profiles.upsert_profile(
            user_id, display_name=display_name, display_name_provided=True
        )
