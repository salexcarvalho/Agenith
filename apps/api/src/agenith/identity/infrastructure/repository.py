from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.identity.domain.entities import UserPreference
from agenith.identity.infrastructure.models import (
    AuthAuditEventModel,
    EmailVerificationTokenModel,
    PasswordResetTokenModel,
    SessionModel,
    UserModel,
    UserPreferenceModel,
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
