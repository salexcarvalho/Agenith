from __future__ import annotations

import logging
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.domain.password_policy import validate_password
from agenith.identity.infrastructure.models import UserModel
from agenith.identity.infrastructure.password_hasher import hash_password
from agenith.identity.infrastructure.repository import UserRepository

logger = logging.getLogger(__name__)


@dataclass
class BootstrapAdminResult:
    created: bool
    email: str


class BootstrapAdminUseCase:
    """Feature 028 — create the initial admin from `.env` on first boot.

    A self-service way to get a working login on a fresh local stack without the frontend
    register screen (which was removed by product decision). Only runs when both env vars are
    set. Idempotent: once the account exists it is left untouched — never re-hashes the
    password, never revokes sessions — so the variables can stay in `.env` safely.
    """

    def __init__(self, users: UserRepository, db: DbSession, settings: Settings) -> None:
        self._users = users
        self._db = db
        self._settings = settings

    def execute(self) -> BootstrapAdminResult | None:
        email = self._settings.BOOTSTRAP_ADMIN_EMAIL.strip().lower()
        password = self._settings.BOOTSTRAP_ADMIN_PASSWORD

        if not email or not password:
            return None

        if validate_password(password):
            logger.warning(
                "BOOTSTRAP_ADMIN_PASSWORD for %s violates the password policy; skipping bootstrap.",
                email,
            )
            return BootstrapAdminResult(created=False, email=email)

        existing = self._users.get_by_email(email)
        if existing is not None:
            logger.info("Bootstrap admin %s already exists; skipping creation.", email)
            return BootstrapAdminResult(created=False, email=email)

        now = datetime.now(UTC)
        user = UserModel(
            id=uuid.uuid4(),
            email=email,
            password_hash=hash_password(password),
            email_verified_at=now,
            created_at=now,
            updated_at=now,
        )
        self._users.create(user)
        self._db.commit()

        logger.info("Bootstrap admin %s created (email-verified).", email)
        return BootstrapAdminResult(created=True, email=email)