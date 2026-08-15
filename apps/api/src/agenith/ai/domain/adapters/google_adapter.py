"""Google (Gemini) adapter (feature 011, research.md Decision 2). httpx only, no vendor SDK."""
from __future__ import annotations

import httpx

from agenith.ai.domain.adapters.base import NormalizedRequest, NormalizedResponse
from agenith.ai.domain.errors import ProviderCallFailed


class GoogleAdapter:
    def call(self, client: httpx.Client, api_key: str, request: NormalizedRequest) -> NormalizedResponse:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{request.model_id}:generateContent"
        contents = [
            {"role": m.get("role", "user"), "parts": [{"text": m.get("content", "")}]} for m in request.messages
        ]
        try:
            response = client.post(url, params={"key": api_key}, json={"contents": contents})
            response.raise_for_status()
        except httpx.HTTPError:
            raise ProviderCallFailed("provider_call_failed") from None

        body = response.json()
        candidate = body["candidates"][0]
        parts = candidate.get("content", {}).get("parts", [])
        text = "".join(p.get("text", "") for p in parts)
        usage = body.get("usageMetadata", {})
        return NormalizedResponse(
            content=text,
            finish_reason=candidate.get("finishReason", "STOP"),
            input_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
        )
