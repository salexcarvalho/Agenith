from __future__ import annotations

from typing import Any, Protocol

WINDOW_SECONDS = 15 * 60
MAX_ATTEMPTS = 5


class RedisLike(Protocol):
    def incr(self, key: str) -> Any: ...
    def expire(self, key: str, seconds: int) -> Any: ...
    def ttl(self, key: str) -> Any: ...


class RateLimiter:
    """Fixed-window rate limiter backed by Redis. Ephemeral, non-authoritative (Constitution X)."""

    def __init__(self, redis_client: RedisLike, key_prefix: str) -> None:
        self._redis = redis_client
        self._key_prefix = key_prefix

    def _key(self, identifier: str) -> str:
        return f"{self._key_prefix}:{identifier}"

    def check_and_increment(self, identifier: str) -> tuple[bool, int]:
        """Return (allowed, retry_after_seconds). Increments the attempt counter unconditionally;
        callers should only call this once per attempt."""
        key = self._key(identifier)
        count = int(self._redis.incr(key))
        if count == 1:
            self._redis.expire(key, WINDOW_SECONDS)
        if count > MAX_ATTEMPTS:
            retry_after = int(self._redis.ttl(key))
            return False, max(retry_after, 0)
        return True, 0
