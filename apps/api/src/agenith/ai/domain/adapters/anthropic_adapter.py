"""Anthropic adapter (feature 011, research.md Decision 2). httpx only, no vendor SDK."""
from __future__ import annotations

import httpx

from agenith.ai.domain.adapters.base import NormalizedRequest, NormalizedResponse
from agenith.ai.domain.errors import ProviderCallFailed

_BASE_URL = "https://api.anthropic.com/v1/messages"


class AnthropicAdapter:
    def call(self, client: httpx.Client, api_key: str, request: NormalizedRequest) -> NormalizedResponse:
        try:
            response = client.post(
                _BASE_URL,
                headers={"x-api-key": api_key, "anthropic-version": "2023-06-01"},
                json={"model": request.model_id, "messages": request.messages, "max_tokens": 4096},
            )
            response.raise_for_status()
        except httpx.HTTPError:
            raise ProviderCallFailed("provider_call_failed") from None

        body = response.json()
        content_blocks = body.get("content", [])
        text = "".join(block.get("text", "") for block in content_blocks)
        usage = body.get("usage", {})
        return NormalizedResponse(
            content=text,
            finish_reason=body.get("stop_reason", "end_turn"),
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
        )
