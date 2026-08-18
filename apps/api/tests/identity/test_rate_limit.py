from agenith.identity.infrastructure.rate_limiter import MAX_ATTEMPTS, RateLimiter


class FakeRedis:
    """Minimal fake mirroring the RedisLike contract, not real Redis behavior."""

    def __init__(self) -> None:
        self._counters: dict[str, int] = {}
        self._ttls: dict[str, int] = {}

    def incr(self, key: str) -> int:
        self._counters[key] = self._counters.get(key, 0) + 1
        return self._counters[key]

    def expire(self, key: str, seconds: int) -> None:
        self._ttls[key] = seconds

    def ttl(self, key: str) -> int:
        return self._ttls.get(key, -1)

    def get(self, key: str) -> int | None:
        return self._counters.get(key)

    def delete(self, key: str) -> None:
        self._counters.pop(key, None)
        self._ttls.pop(key, None)


def test_allows_up_to_max_attempts() -> None:
    limiter = RateLimiter(FakeRedis(), key_prefix="auth:login_attempts")
    for _ in range(MAX_ATTEMPTS):
        allowed, retry_after = limiter.check_and_increment("user@example.com")
        assert allowed is True
        assert retry_after == 0


def test_blocks_after_max_attempts_with_retry_after() -> None:
    limiter = RateLimiter(FakeRedis(), key_prefix="auth:login_attempts")
    for _ in range(MAX_ATTEMPTS):
        limiter.check_and_increment("user@example.com")

    allowed, retry_after = limiter.check_and_increment("user@example.com")
    assert allowed is False
    assert retry_after == 15 * 60


def test_different_identifiers_have_independent_counters() -> None:
    limiter = RateLimiter(FakeRedis(), key_prefix="auth:login_attempts")
    for _ in range(MAX_ATTEMPTS):
        limiter.check_and_increment("user-a@example.com")

    allowed, _ = limiter.check_and_increment("user-b@example.com")
    assert allowed is True


def test_check_does_not_consume_an_attempt() -> None:
    """`check` is a read: polling it must never move the account toward a lockout."""
    limiter = RateLimiter(FakeRedis(), key_prefix="auth:login_attempts")
    for _ in range(MAX_ATTEMPTS * 3):
        allowed, retry_after = limiter.check("user@example.com")
        assert allowed is True
        assert retry_after == 0


def test_only_registered_failures_lead_to_a_block() -> None:
    limiter = RateLimiter(FakeRedis(), key_prefix="auth:login_attempts")
    for _ in range(MAX_ATTEMPTS):
        assert limiter.check("user@example.com")[0] is True
        limiter.register_failure("user@example.com")

    allowed, retry_after = limiter.check("user@example.com")
    assert allowed is False
    assert retry_after == 15 * 60


def test_reset_clears_the_window_after_a_success() -> None:
    """A successful login must not leave the user closer to a lockout than before."""
    limiter = RateLimiter(FakeRedis(), key_prefix="auth:login_attempts")
    for _ in range(MAX_ATTEMPTS - 1):
        limiter.register_failure("user@example.com")

    limiter.reset("user@example.com")

    for _ in range(MAX_ATTEMPTS):
        assert limiter.check("user@example.com")[0] is True
        limiter.register_failure("user@example.com")
    assert limiter.check("user@example.com")[0] is False
