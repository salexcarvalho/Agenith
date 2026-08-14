from __future__ import annotations

from datetime import UTC, datetime

from agenith.identity.domain.errors import TokenInvalid
from agenith.identity.infrastructure.repository import (
    EmailVerificationTokenRepository,
    UserRepository,
)
from agenith.identity.infrastructure.token_generator import hash_token


class VerifyEmailUseCase:
    def __init__(
        self,
        users: UserRepository,
        verification_tokens: EmailVerificationTokenRepository,
    ) -> None:
        self._users = users
        self._verification_tokens = verification_tokens

    def execute(self, raw_token: str) -> None:
        now = datetime.now(UTC)
        token_hash = hash_token(raw_token)
        token = self._verification_tokens.get_by_hash(token_hash)

        if token is None or token.used_at is not None or token.expires_at <= now:
            raise TokenInvalid()

        user = self._users.get_by_id(token.user_id)
        if user is None:
            raise TokenInvalid()

        user.email_verified_at = now
        self._users.save(user)

        token.used_at = now
        self._verification_tokens.save(token)
