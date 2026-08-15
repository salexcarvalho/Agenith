"""Normalized request/response shapes and the ProviderAdapter protocol (feature 011, research.md Decision 2).

Constitution VII: gateway.py never sees provider-specific request/response formats, only this
normalized interface. Adapters use `httpx` (a generic HTTP client), never a vendor SDK.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

import httpx


@dataclass(frozen=True)
class NormalizedRequest:
    model_id: str
    messages: list[dict]


@dataclass(frozen=True)
class NormalizedResponse:
    content: str
    finish_reason: str
    input_tokens: int | None
    output_tokens: int | None


class ProviderAdapter(Protocol):
    """One implementation per provider. `api_key` is the already-decrypted credential —

    adapters must inject it into the outbound request's Authorization header only, and must
    never let it appear in a raised exception's message.
    """

    def call(self, client: httpx.Client, api_key: str, request: NormalizedRequest) -> NormalizedResponse: ...
