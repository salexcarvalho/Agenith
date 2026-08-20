"""Feature 038 US1 — OpenRouter provider (T003)."""
import httpx

from agenith.ai.domain import gateway
from agenith.ai.domain.adapters.base import NormalizedRequest
from agenith.ai.domain.provider_registry import is_supported_provider, validate_key_format


class TestOpenRouterRegistry:
    def test_supported_and_key_format(self):
        assert is_supported_provider("openrouter")
        assert validate_key_format("openrouter", "sk-or-" + "a" * 24)
        assert not validate_key_format("openrouter", "sk-" + "a" * 24)
        assert not validate_key_format("openrouter", "or-" + "a" * 24)


class TestOpenRouterGateway:
    def test_invocation_normalizes_response(self):
        def handler(request: httpx.Request) -> httpx.Response:
            assert "openrouter.ai" in str(request.url)
            assert request.headers["Authorization"].startswith("Bearer sk-or-")
            return httpx.Response(200, json={
                "choices": [{"message": {"content": "olá"}, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": 7, "completion_tokens": 3},
            })

        result = gateway.invoke(
            "openrouter", "sk-or-" + "a" * 24,
            NormalizedRequest(model_id="qwen/qwen3-coder", messages=[{"role": "user", "content": "oi"}]),
            transport=httpx.MockTransport(handler),
        )
        assert result.status == "success"
        assert result.response.content == "olá"
        assert (result.response.input_tokens, result.response.output_tokens) == (7, 3)

    def test_provider_failure_bounded(self):
        calls = {"n": 0}

        def handler(request: httpx.Request) -> httpx.Response:
            calls["n"] += 1
            return httpx.Response(500)

        result = gateway.invoke(
            "openrouter", "sk-or-" + "a" * 24,
            NormalizedRequest(model_id="m", messages=[]),
            transport=httpx.MockTransport(handler),
        )
        assert result.status == "failure"
        assert calls["n"] == gateway.MAX_ATTEMPTS
