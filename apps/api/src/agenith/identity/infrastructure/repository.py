from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.identity.domain.entities import UserPreference, UserProfile
from agenith.identity.infrastructure.models import (
    AuthAuditEventModel,
    EmailVerificationTokenModel,
    PasswordResetTokenModel,
    SessionModel,
    UserModel,
    UserPreferenceModel,
    UserProfileModel,
)


class UserRepository:
    def __init__(self, db: DbSession) -> None:
        self._db = db

    def create(self, user: UserModel) -> UserModel:
        self._db.add(user)
        self._db.flush()
        return user

    def get_by_id(self, user_id: uuid.UUID) -> UserModel | None:
        return self._db.get(UserModel, user_id)

    def get_by_email(self, email: str) -> UserModel | None:
        stmt = select(UserModel).where(UserModel.email.ilike(email))
        return self._db.execute(stmt).scalar_one_or_none()

    def save(self, user: UserModel) -> None:
        self._db.add(user)
        self._db.flush()


class EmailVerificationTokenRepository:
    def __init__(self, db: DbSession) -> None:
        self._db = db

    def create(self, token: EmailVerificationTokenModel) -> EmailVerificationTokenModel:
        self._db.add(token)
        self._db.flush()
        return token

    def get_by_hash(self, token_hash: str) -> EmailVerificationTokenModel | None:
        stmt = select(EmailVerificationTokenModel).where(
            EmailVerificationTokenModel.token_hash == token_hash
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def invalidate_unused_for_user(self, user_id: uuid.UUID, now) -> None:
        stmt = select(EmailVerificationTokenModel).where(
            EmailVerificationTokenModel.user_id == user_id,
            EmailVerificationTokenModel.used_at.is_(None),
        )
        for token in self._db.execute(stmt).scalars():
            token.used_at = now
        self._db.flush()

    def save(self, token: EmailVerificationTokenModel) -> None:
        self._db.add(token)
        self._db.flush()


class PasswordResetTokenRepository:
    def __init__(self, db: DbSession) -> None:
        self._db = db

    def create(self, token: PasswordResetTokenModel) -> PasswordResetTokenModel:
        self._db.add(token)
        self._db.flush()
        return token

    def get_by_hash(self, token_hash: str) -> PasswordResetTokenModel | None:
        stmt = select(PasswordResetTokenModel).where(
            PasswordResetTokenModel.token_hash == token_hash
        )
        return self._db.execute(stmt).scalar_one_or_none()

    def save(self, token: PasswordResetTokenModel) -> None:
        self._db.add(token)
        self._db.flush()


class SessionRepository:
    def __init__(self, db: DbSession) -> None:
        self._db = db

    def create(self, session: SessionModel) -> SessionModel:
        self._db.add(session)
        self._db.flush()
        return session

    def get_by_id(self, session_id: uuid.UUID) -> SessionModel | None:
        return self._db.get(SessionModel, session_id)

    def list_active_for_user(self, user_id: uuid.UUID) -> list[SessionModel]:
        stmt = select(SessionModel).where(
            SessionModel.user_id == user_id, SessionModel.revoked_at.is_(None)
        )
        return list(self._db.execute(stmt).scalars())

    def revoke_all_for_user(self, user_id: uuid.UUID, now) -> None:
        for session in self.list_active_for_user(user_id):
            session.revoked_at = now
        self._db.flush()

    def save(self, session: SessionModel) -> None:
        self._db.add(session)
        self._db.flush()


class AuthAuditEventRepository:
    def __init__(self, db: DbSession) -> None:
        self._db = db

    def create(self, event: AuthAuditEventModel) -> AuthAuditEventModel:
        self._db.add(event)
        self._db.flush()
        return event


class UserPreferenceRepository:
    def __init__(self, db: DbSession) -> None:
        self._db = db

    def get_preferences(self, user_id: uuid.UUID) -> UserPreference:
        """Get user preferences, returning defaults if no row exists."""
        stmt = select(UserPreferenceModel).where(UserPreferenceModel.user_id == user_id)
        pref_model = self._db.execute(stmt).scalar_one_or_none()

        if pref_model:
            return UserPreference(
                id=pref_model.id,
                user_id=pref_model.user_id,
                locale=pref_model.locale,
                theme=pref_model.theme,
                created_at=pref_model.created_at,
                updated_at=pref_model.updated_at,
            )

        # Return default preferences if no row exists
        return UserPreference(
            id=uuid.uuid4(),
            user_id=user_id,
            locale="en-US",
            theme="system",
            created_at=None,  # type: ignore
            updated_at=None,  # type: ignore
        )

    def upsert_preferences(
        self, user_id: uuid.UUID, locale: str | None = None, theme: str | None = None
    ) -> UserPreference:
        """Update user preferences, creating row on first write if needed."""
        stmt = select(UserPreferenceModel).where(UserPreferenceModel.user_id == user_id)
        pref_model = self._db.execute(stmt).scalar_one_or_none()

        if pref_model:
            if locale is not None:
                pref_model.locale = locale
            if theme is not None:
                pref_model.theme = theme
        else:
            # Lazy creation on first write
            pref_model = UserPreferenceModel(
                user_id=user_id,
                locale=locale or "en-US",
                theme=theme or "system",
            )
            self._db.add(pref_model)

        self._db.flush()

        return UserPreference(
            id=pref_model.id,
            user_id=pref_model.user_id,
            locale=pref_model.locale,
            theme=pref_model.theme,
            created_at=pref_model.created_at,
            updated_at=pref_model.updated_at,
        )


class UserProfileRepository:
    """Feature 023 — get-or-default / upsert-on-first-write, mirroring UserPreferenceRepository's
    established pattern exactly."""

    def __init__(self, db: DbSession) -> None:
        self._db = db

    def get_profile(self, user_id: uuid.UUID) -> UserProfile:
        stmt = select(UserProfileModel).where(UserProfileModel.user_id == user_id)
        model = self._db.execute(stmt).scalar_one_or_none()

        if model:
            return UserProfile(
                user_id=model.user_id,
                display_name=model.display_name,
                avatar_object_key=model.avatar_object_key,
                avatar_content_type=model.avatar_content_type,
                updated_at=model.updated_at,
            )

        return UserProfile(
            user_id=user_id,
            display_name=None,
            avatar_object_key=None,
            avatar_content_type=None,
            updated_at=None,  # type: ignore
        )

    def upsert_profile(
        self,
        user_id: uuid.UUID,
        display_name: str | None = None,
        display_name_provided: bool = False,
        avatar_object_key: str | None = None,
        avatar_content_type: str | None = None,
        avatar_provided: bool = False,
    ) -> UserProfile:
        stmt = select(UserProfileModel).where(UserProfileModel.user_id == user_id)
        model = self._db.execute(stmt).scalar_one_or_none()

        if model is None:
            model = UserProfileModel(user_id=user_id)
            self._db.add(model)

        if display_name_provided:
            model.display_name = display_name
        if avatar_provided:
            model.avatar_object_key = avatar_object_key
            model.avatar_content_type = avatar_content_type

        self._db.flush()

        return UserProfile(
            user_id=model.user_id,
            display_name=model.display_name,
            avatar_object_key=model.avatar_object_key,
            avatar_content_type=model.avatar_content_type,
            updated_at=model.updated_at,
        )
