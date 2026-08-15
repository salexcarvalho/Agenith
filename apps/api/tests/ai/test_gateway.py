"""Unit tests for domain/gateway.py's bounded retry loop (feature 011, FR-004)."""
import httpx

from agenith.ai.domain.adapters.base import NormalizedRequest
from agenith.ai.domain.gateway import MAX_ATTEMPTS, invoke


class TestBoundedRetry:
    def test_bounded_attempts_no_infinite_retry(self):
        attempts = {"count": 0}

        def handler(request):
            attempts["count"] += 1
            return httpx.Response(500, json={})

        result = invoke(
            "openai", "sk-test", NormalizedRequest(model_id="gpt-4.1", messages=[]), transport=httpx.MockTransport(handler)
        )

        assert attempts["count"] == MAX_ATTEMPTS
        assert result.status == "failure"
        assert result.error_code == "provider_call_failed"

    def test_succeeds_immediately_without_exhausting_retries(self):
        attempts = {"count": 0}

        def handler(request):
            attempts["count"] += 1
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}], "usage": {}},
            )

        result = invoke(
            "openai", "sk-test", NormalizedRequest(model_id="gpt-4.1", messages=[]), transport=httpx.MockTransport(handler)
        )

        assert attempts["count"] == 1
        assert result.status == "success"
        assert result.response is not None
        assert result.response.content == "hi"

    def test_succeeds_after_transient_failures_within_bound(self):
        attempts = {"count": 0}

        def handler(request):
            attempts["count"] += 1
            if attempts["count"] < MAX_ATTEMPTS:
                return httpx.Response(500, json={})
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "recovered"}, "finish_reason": "stop"}], "usage": {}},
            )

        result = invoke(
            "openai", "sk-test", NormalizedRequest(model_id="gpt-4.1", messages=[]), transport=httpx.MockTransport(handler)
        )

        assert attempts["count"] == MAX_ATTEMPTS
        assert result.status == "success"
