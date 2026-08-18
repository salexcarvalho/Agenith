from __future__ import annotations

from typing import Any, Protocol

WINDOW_SECONDS = 15 * 60
MAX_ATTEMPTS = 5


class RedisLike(Protocol):
    def incr(self, key: str) -> Any: ...
    def expire(self, key: str, seconds: int) -> Any: ...
    def ttl(self, key: str) -> Any: ...
    def get(self, key: str) -> Any: ...
    def delete(self, key: str) -> Any: ...


class RateLimiter:
    """Fixed-window rate limiter backed by Redis. Ephemeral, non-authoritative (Constitution X)."""

    def __init__(self, redis_client: RedisLike, key_prefix: str) -> None:
        self._redis = redis_client
        self._key_prefix = key_prefix

    def _key(self, identifier: str) -> str:
        return f"{self._key_prefix}:{identifier}"

    def check_and_increment(self, identifier: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds). Increments the attempt counter unconditionally;
        callers should only call this once per attempt.

        Use this where every attempt is itself the thing being limited (registration,
        password-reset requests). For credential checks, use `check` + `register_failure` +
        `reset` so a legitimate user is not locked out by their own successful logins.
        """
        key = self._key(identifier)
        count = int(self._redis.incr(key))
        if count == 1:
            self._redis.expire(key, WINDOW_SECONDS)
        if count > MAX_ATTEMPTS:
            retry_after = int(self._redis.ttl(key))
            return False, max(retry_after, 0)
        return True, 0

    def check(self, identifier: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds) without recording an attempt."""
        key = self._key(identifier)
        raw = self._redis.get(key)
        count = int(raw) if raw is not None else 0
        if count >= MAX_ATTEMPTS:
            retry_after = int(self._redis.ttl(key))
            return False, max(retry_after, 0)
        return True, 0

    def register_failure(self, identifier: str) -> None:
        """Record one failed attempt against the current window."""
        key = self._key(identifier)
        if int(self._redis.incr(key)) == 1:
            self._redis.expire(key, WINDOW_SECONDS)

    def reset(self, identifier: str) -> None:
        """Clear the window after a successful attempt."""
        self._redis.delete(self._key(identifier))
