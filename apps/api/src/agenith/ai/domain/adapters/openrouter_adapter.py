"""OpenRouter adapter (feature 038). OpenAI-compatible chat completions; httpx only,
no vendor SDK (Constitution VII)."""
from __future__ import annotations

import httpx

from agenith.ai.domain.adapters.base import NormalizedRequest, NormalizedResponse
from agenith.ai.domain.errors import ProviderCallFailed

_BASE_URL = "https://openrouter.ai/api/v1/chat/completions"


class OpenRouterAdapter:
    def call(self, client: httpx.Client, api_key: str, request: NormalizedRequest) -> NormalizedResponse:
        try:
            response = client.post(
                _BASE_URL,
                headers={"Authorization": f"Bearer {api_key}"},
                json={"model": request.model_id, "messages": request.messages},
            )
            response.raise_for_status()
        except httpx.HTTPError:
            raise ProviderCallFailed("provider_call_failed") from None

        body = response.json()
        choice = body["choices"][0]
        usage = body.get("usage", {})
        return NormalizedResponse(
            content=choice["message"]["content"],
            finish_reason=choice.get("finish_reason", "stop"),
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )
