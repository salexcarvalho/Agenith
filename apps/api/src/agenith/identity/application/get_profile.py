"""Get User Profile use case (feature 023)."""

from __future__ import annotations

import uuid

from agenith.identity.domain.entities import UserProfile
from agenith.identity.infrastructure.repository import UserProfileRepository


class GetProfileUseCase:
    def __init__(self, profiles: UserProfileRepository) -> None:
        self._profiles = profiles

    def execute(self, user_id: uuid.UUID) -> UserProfile:
        """Get the user's profile, returning defaults if no row exists yet."""
        return self._profiles.get_profile(user_id)
