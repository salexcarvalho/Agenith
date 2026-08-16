from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID


class LifecycleState(str, Enum):
    """User account lifecycle (feature 025)."""

    ACTIVE = "active"
    INACTIVE = "inactive"
    DELETED = "deleted"


@dataclass
class User:
    id: UUID
    email: str
    password_hash: str
    email_verified_at: datetime | None
    created_at: datetime
    updated_at: datetime
    lifecycle_state: LifecycleState = LifecycleState.ACTIVE
    deactivated_by_user_id: UUID | None = None
    lifecycle_changed_at: datetime | None = None

    @property
    def is_verified(self) -> bool:
        return self.email_verified_at is not None


@dataclass
class EmailVerificationToken:
    id: UUID
    user_id: UUID
    token_hash: str
    expires_at: datetime
    used_at: datetime | None
    created_at: datetime

    def is_valid(self, now: datetime) -> bool:
        return self.used_at is None and self.expires_at > now


@dataclass
class PasswordResetToken:
    id: UUID
    user_id: UUID
    token_hash: str
    expires_at: datetime
    used_at: datetime | None
    created_at: datetime

    def is_valid(self, now: datetime) -> bool:
        return self.used_at is None and self.expires_at > now


@dataclass
class Session:
    id: UUID
    user_id: UUID
    created_at: datetime
    last_used_at: datetime
    revoked_at: datetime | None
    client_descriptor: str | None

    def is_active(self, now: datetime, idle_timeout_seconds: int) -> bool:
        if self.revoked_at is not None:
            return False
        idle_seconds = (now - self.last_used_at).total_seconds()
        return idle_seconds <= idle_timeout_seconds


@dataclass
class UserPreference:
    id: UUID
    user_id: UUID
    locale: str
    theme: str
    created_at: datetime
    updated_at: datetime


@dataclass
class UserProfile:
    """Account-facing projection of User (feature 023) — display name and avatar, additive to
    the authentication-critical User entity, not a replacement for it."""

    user_id: UUID
    display_name: str | None
    avatar_object_key: str | None
    avatar_content_type: str | None
    updated_at: datetime
