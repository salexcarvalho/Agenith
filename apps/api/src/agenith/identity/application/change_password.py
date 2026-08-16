"""Change Password (in-session) use case (feature 023).

Independent of the existing forgot-password-by-email flow (feature 002) — requires the
current password, not a token, matching the security precedent register.py already sets for
new passwords (validate_password policy check).
"""

from __future__ import annotations

import uuid

from agenith.identity.domain.errors import InvalidCurrentPassword, InvalidPassword
from agenith.identity.domain.password_policy import validate_password
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.password_hasher import hash_password, verify_password
from agenith.identity.infrastructure.repository import UserRepository


class ChangePasswordUseCase:
    def __init__(self, users: UserRepository, audit: AuditWriter) -> None:
        self._users = users
        self._audit = audit

    def execute(self, user_id: uuid.UUID, current_password: str, new_password: str) -> None:
        user = self._users.get_by_id(user_id)
        if user is None or not verify_password(current_password, user.password_hash):
            self._audit.record("password_change_failure", user_id)
            raise InvalidCurrentPassword()

        violations = validate_password(new_password)
        if violations:
            raise InvalidPassword(violations)

        user.password_hash = hash_password(new_password)
        self._users.save(user)
        self._audit.record("password_changed", user_id)
