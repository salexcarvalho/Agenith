"""Remove Avatar use case (feature 023)."""

from __future__ import annotations

import uuid

from agenith.identity.infrastructure.repository import UserProfileRepository
from agenith.storage.port import StoragePort


def remove_avatar(profiles: UserProfileRepository, storage: StoragePort, user_id: uuid.UUID) -> None:
    profile = profiles.get_profile(user_id)
    if profile.avatar_object_key:
        storage.delete(profile.avatar_object_key)
    profiles.upsert_profile(user_id, avatar_object_key=None, avatar_content_type=None, avatar_provided=True)
