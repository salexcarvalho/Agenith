"""Unit tests for provider adapters (feature 011) — mocked HTTP via httpx.MockTransport,
never a real network call (no real credentials exist in this environment).
"""
import httpx
import pytest

from agenith.ai.domain.adapters.anthropic_adapter import AnthropicAdapter
from agenith.ai.domain.adapters.base import NormalizedRequest
from agenith.ai.domain.adapters.google_adapter import GoogleAdapter
from agenith.ai.domain.adapters.nvidia_adapter import NvidiaAdapter
from agenith.ai.domain.adapters.openai_adapter import OpenAiAdapter
from agenith.ai.domain.errors import ProviderCallFailed


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


class TestOpenAiAdapter:
    def test_normalizes_response(self):
        def handler(request):
            assert request.headers["authorization"] == "Bearer sk-test"
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 3, "completion_tokens": 2},
                },
            )

        response = OpenAiAdapter().call(
            _client(handler), "sk-test", NormalizedRequest(model_id="gpt-4.1", messages=[{"role": "user", "content": "hey"}])
        )
        assert response.content == "hi"
        assert response.finish_reason == "stop"
        assert response.input_tokens == 3
        assert response.output_tokens == 2

    def test_http_error_raises_provider_call_failed_without_leaking_key(self):
        def handler(request):
            return httpx.Response(500, json={"error": "boom"})

        with pytest.raises(ProviderCallFailed) as exc_info:
            OpenAiAdapter().call(
                _client(handler), "sk-super-secret-value", NormalizedRequest(model_id="gpt-4.1", messages=[])
            )
        assert "sk-super-secret-value" not in str(exc_info.value)
        assert exc_info.value.error_code == "provider_call_failed"


class TestAnthropicAdapter:
    def test_normalizes_response(self):
        def handler(request):
            assert request.headers["x-api-key"] == "sk-ant-test"
            return httpx.Response(
                200,
                json={
                    "content": [{"type": "text", "text": "hi"}],
                    "stop_reason": "end_turn",
                    "usage": {"input_tokens": 4, "output_tokens": 6},
                },
            )

        response = AnthropicAdapter().call(
            _client(handler), "sk-ant-test", NormalizedRequest(model_id="claude-3", messages=[])
        )
        assert response.content == "hi"
        assert response.input_tokens == 4
        assert response.output_tokens == 6

    def test_http_error_raises_provider_call_failed_without_leaking_key(self):
        def handler(request):
            return httpx.Response(503, json={})

        with pytest.raises(ProviderCallFailed) as exc_info:
            AnthropicAdapter().call(
                _client(handler), "sk-ant-super-secret-value", NormalizedRequest(model_id="claude-3", messages=[])
            )
        assert "sk-ant-super-secret-value" not in str(exc_info.value)


class TestGoogleAdapter:
    def test_normalizes_response(self):
        def handler(request):
            assert request.url.params["key"] == "AIza-test"
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {"content": {"parts": [{"text": "hi"}]}, "finishReason": "STOP"}
                    ],
                    "usageMetadata": {"promptTokenCount": 7, "candidatesTokenCount": 8},
                },
            )

        response = GoogleAdapter().call(
            _client(handler), "AIza-test", NormalizedRequest(model_id="gemini-2.5", messages=[{"role": "user", "content": "hey"}])
        )
        assert response.content == "hi"
        assert response.input_tokens == 7
        assert response.output_tokens == 8

    def test_http_error_raises_provider_call_failed_without_leaking_key(self):
        def handler(request):
            return httpx.Response(500, json={})

        with pytest.raises(ProviderCallFailed) as exc_info:
            GoogleAdapter().call(
                _client(handler), "AIza-super-secret-value", NormalizedRequest(model_id="gemini-2.5", messages=[])
            )
        assert "AIza-super-secret-value" not in str(exc_info.value)


class TestNvidiaAdapter:
    def test_normalizes_response(self):
        def handler(request):
            assert request.headers["authorization"] == "Bearer nvapi-test"
            return httpx.Response(
                200,
                json={
                    "choices": [{"message": {"content": "hi"}, "finish_reason": "stop"}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1},
                },
            )

        response = NvidiaAdapter().call(
            _client(handler), "nvapi-test", NormalizedRequest(model_id="llama-3", messages=[])
        )
        assert response.content == "hi"

    def test_http_error_raises_provider_call_failed_without_leaking_key(self):
        def handler(request):
            return httpx.Response(500, json={})

        with pytest.raises(ProviderCallFailed) as exc_info:
            NvidiaAdapter().call(
                _client(handler), "nvapi-super-secret-value", NormalizedRequest(model_id="llama-3", messages=[])
            )
        assert "nvapi-super-secret-value" not in str(exc_info.value)
