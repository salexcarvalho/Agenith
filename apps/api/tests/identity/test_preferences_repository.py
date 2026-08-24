"""Tests for UserPreferenceRepository."""

import uuid
from collections.abc import Iterator
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session as DbSession

from agenith.identity.infrastructure.models import UserModel, UserPreferenceModel
from agenith.identity.infrastructure.repository import UserPreferenceRepository


@pytest.fixture
def db(db_session_factory) -> Iterator[DbSession]:
    session = db_session_factory()
    yield session
    session.close()


@pytest.fixture
def user(db: DbSession) -> UserModel:
    """Create a test user."""
    user = UserModel(
        id=uuid.uuid4(),
        email="test@example.com",
        password_hash="hashed_password",
        email_verified_at=datetime.now(UTC),
    )
    db.add(user)
    db.commit()
    return user


class TestUserPreferenceRepository:
    def test_get_preferences_returns_defaults_when_no_row_exists(self, db: DbSession, user: UserModel) -> None:
        """When no UserPreference row exists, return defaults (en-US, system)."""
        repo = UserPreferenceRepository(db)
        prefs = repo.get_preferences(user.id)

        assert prefs.user_id == user.id
        assert prefs.locale == "en-US"
        assert prefs.theme == "system"

    def test_get_preferences_returns_saved_preferences(self, db: DbSession, user: UserModel) -> None:
        """When a UserPreference row exists, return its values."""
        # Create and save a preference
        pref_model = UserPreferenceModel(
            user_id=user.id,
            locale="pt-BR",
            theme="dark",
        )
        db.add(pref_model)
        db.commit()

        repo = UserPreferenceRepository(db)
        prefs = repo.get_preferences(user.id)

        assert prefs.user_id == user.id
        assert prefs.locale == "pt-BR"
        assert prefs.theme == "dark"

    def test_upsert_preferences_creates_row_on_first_write(self, db: DbSession, user: UserModel) -> None:
        """Upsert creates a new row when none exists."""
        repo = UserPreferenceRepository(db)
        prefs = repo.upsert_preferences(user.id, locale="pt-BR", theme="light")

        assert prefs.user_id == user.id
        assert prefs.locale == "pt-BR"
        assert prefs.theme == "light"

        # Verify it persists in the database
        db.commit()

        # Read it back
        prefs2 = repo.get_preferences(user.id)
        assert prefs2.locale == "pt-BR"
        assert prefs2.theme == "light"

    def test_upsert_preferences_updates_existing_row(self, db: DbSession, user: UserModel) -> None:
        """Upsert updates an existing row."""
        pref_model = UserPreferenceModel(
            user_id=user.id,
            locale="en-US",
            theme="system",
        )
        db.add(pref_model)
        db.commit()

        repo = UserPreferenceRepository(db)
        prefs = repo.upsert_preferences(user.id, locale="pt-BR", theme="dark")

        assert prefs.locale == "pt-BR"
        assert prefs.theme == "dark"

        # Verify persistence
        db.commit()
        prefs2 = repo.get_preferences(user.id)
        assert prefs2.locale == "pt-BR"
        assert prefs2.theme == "dark"

    def test_upsert_preferences_partial_update_locale_only(self, db: DbSession, user: UserModel) -> None:
        """Upsert with only locale parameter updates only locale."""
        pref_model = UserPreferenceModel(
            user_id=user.id,
            locale="en-US",
            theme="light",
        )
        db.add(pref_model)
        db.commit()

        repo = UserPreferenceRepository(db)
        prefs = repo.upsert_preferences(user.id, locale="pt-BR")

        assert prefs.locale == "pt-BR"
        assert prefs.theme == "light"  # Unchanged

    def test_upsert_preferences_partial_update_theme_only(self, db: DbSession, user: UserModel) -> None:
        """Upsert with only theme parameter updates only theme."""
        pref_model = UserPreferenceModel(
            user_id=user.id,
            locale="en-US",
            theme="light",
        )
        db.add(pref_model)
        db.commit()

        repo = UserPreferenceRepository(db)
        prefs = repo.upsert_preferences(user.id, theme="dark")

        assert prefs.locale == "en-US"  # Unchanged
        assert prefs.theme == "dark"

    def test_lazy_creation_does_not_persist_until_commit(
        self, db: DbSession, user: UserModel, db_session_factory
    ) -> None:
        """Lazy creation is flushed (visible in-session) but not committed until explicit commit."""
        repo = UserPreferenceRepository(db)
        repo.upsert_preferences(user.id, locale="pt-BR")

        # Visible within the same (uncommitted) session after flush.
        prefs = repo.get_preferences(user.id)
        assert prefs.locale == "pt-BR"

        # A genuinely independent session must NOT see the uncommitted row.
        other_db = db_session_factory()
        try:
            other_prefs = UserPreferenceRepository(other_db).get_preferences(user.id)
            assert other_prefs.locale == "en-US"  # default — row not committed yet
        finally:
            other_db.close()
