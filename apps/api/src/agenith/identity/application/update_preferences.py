"""Update User Preferences use case."""

from __future__ import annotations

import uuid

from agenith.identity.domain.entities import UserPreference
from agenith.identity.infrastructure.repository import UserPreferenceRepository


class UpdatePreferencesUseCase:
    def __init__(self, preferences: UserPreferenceRepository) -> None:
        self._preferences = preferences

    def execute(
        self, user_id: uuid.UUID, locale: str | None = None, theme: str | None = None
    ) -> UserPreference:
        """Update user preferences, creating row on first write if needed."""
        return self._preferences.upsert_preferences(user_id, locale, theme)
