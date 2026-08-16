"""Upload/confirm avatar use cases (feature 023).

Avatars are account-scoped, not project-scoped — they go through the same `StoragePort`
feature 008 uses, but deliberately do NOT create a `FileAttachment` row (that entity's
`project_id` is a required, RBAC-checked field; forcing it nullable for an account-owned
object would weaken an invariant Files relies on elsewhere — see research.md Decision 1).
"""

from __future__ import annotations

import uuid

from agenith.identity.domain.entities import UserProfile
from agenith.identity.domain.errors import IdentityError
from agenith.identity.infrastructure.repository import UserProfileRepository
from agenith.storage.port import StoragePort

# Deliberately narrower than Files' general STORAGE_ALLOWED_CONTENT_TYPES (which permits
# documents/archives) — an avatar is always an image, and the set here is small/fixed enough
# not to need a Settings-configurable allow-list of its own.
AVATAR_ALLOWED_CONTENT_TYPES = frozenset({"image/png", "image/jpeg", "image/webp"})
AVATAR_MAX_SIZE_BYTES = 5_242_880  # 5 MiB


class DisallowedAvatarContentType(IdentityError):
    pass


class AvatarTooLarge(IdentityError):
    pass


def request_avatar_upload(
    storage: StoragePort,
    environment: str,
    user_id: uuid.UUID,
    content_type: str,
    size_bytes: int,
) -> tuple[str, str]:
    """Validate and mint a presigned upload URL.

    Returns:
        (avatar_object_key, presigned_upload_url)
    """
    if content_type not in AVATAR_ALLOWED_CONTENT_TYPES:
        raise DisallowedAvatarContentType(f"content_type {content_type!r} is not allowed")
    if size_bytes > AVATAR_MAX_SIZE_BYTES:
        raise AvatarTooLarge(f"size_bytes {size_bytes} exceeds the avatar maximum")

    extension = content_type.split("/")[-1]
    avatar_object_key = f"{environment}/avatars/{user_id}/{uuid.uuid4()}.{extension}"
    upload_url = storage.presigned_upload_url(
        key=avatar_object_key, content_type=content_type, max_size_bytes=AVATAR_MAX_SIZE_BYTES
    )
    return avatar_object_key, upload_url


def confirm_avatar_upload(
    profiles: UserProfileRepository,
    storage: StoragePort,
    user_id: uuid.UUID,
    avatar_object_key: str,
    content_type: str,
) -> UserProfile:
    """Confirm a completed upload, replacing (and deleting) any previous avatar object."""
    previous = profiles.get_profile(user_id)
    updated = profiles.upsert_profile(
        user_id,
        avatar_object_key=avatar_object_key,
        avatar_content_type=content_type,
        avatar_provided=True,
    )
    if previous.avatar_object_key and previous.avatar_object_key != avatar_object_key:
        storage.delete(previous.avatar_object_key)
    return updated
