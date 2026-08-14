"""Get User Preferences use case."""

from __future__ import annotations

import uuid

from agenith.identity.domain.entities import UserPreference
from agenith.identity.infrastructure.repository import UserPreferenceRepository


class GetPreferencesUseCase:
    def __init__(self, preferences: UserPreferenceRepository) -> None:
        self._preferences = preferences

    def execute(self, user_id: uuid.UUID) -> UserPreference:
        """Get user preferences, returning defaults if no row exists."""
        return self._preferences.get_preferences(user_id)
