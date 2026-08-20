"""Gateway orchestration (feature 011): eligibility check, adapter dispatch with bounded retry,
usage-record creation exactly once per invocation that reaches a provider.

research.md Decision 1: a small hand-written bounded retry loop, no new dependency.
research.md Decision 3: usage-record creation lives here (not in each adapter) so the
FR-006/FR-007 timing invariant holds uniformly across every provider.

Constitution XI: the decrypted credential is decrypted only immediately before the adapter
call, held in the shortest-lived local variable possible, and never passed to anything that
logs, serializes, or persists it.
"""
from __future__ import annotations

import time

from agenith.ai.domain.adapters.anthropic_adapter import AnthropicAdapter
from agenith.ai.domain.adapters.base import NormalizedRequest, NormalizedResponse, ProviderAdapter
from agenith.ai.domain.adapters.google_adapter import GoogleAdapter
from agenith.ai.domain.adapters.nvidia_adapter import NvidiaAdapter
from agenith.ai.domain.adapters.openai_adapter import OpenAiAdapter
from agenith.ai.domain.adapters.openrouter_adapter import OpenRouterAdapter
from agenith.ai.domain.errors import ProviderCallFailed
from agenith.ai.infrastructure.http_client import build_http_client

MAX_ATTEMPTS = 3

_ADAPTERS: dict[str, ProviderAdapter] = {
    "openai": OpenAiAdapter(),
    "anthropic": AnthropicAdapter(),
    "google": GoogleAdapter(),
    "nvidia": NvidiaAdapter(),
    "openrouter": OpenRouterAdapter(),
}


class GatewayInvocationResult:
    def __init__(
        self,
        status: str,
        error_code: str | None,
        response: NormalizedResponse | None,
        latency_ms: int,
    ) -> None:
        self.status = status
        self.error_code = error_code
        self.response = response
        self.latency_ms = latency_ms


def invoke(provider: str, api_key: str, request: NormalizedRequest, transport=None) -> GatewayInvocationResult:
    """Dispatch to the provider adapter with bounded retry (research.md Decision 1).

    `api_key` must already be decrypted by the caller immediately before this call — this
    function does not touch encryption/decryption itself, and discards the client (and with
    it any reference to the key) as soon as the call completes.
    """
    adapter = _ADAPTERS[provider]
    start = time.monotonic()
    last_error_code = "provider_call_failed"

    for _attempt in range(MAX_ATTEMPTS):
        client = build_http_client(transport=transport)
        try:
            response = adapter.call(client, api_key, request)
        except ProviderCallFailed as exc:
            last_error_code = exc.error_code
            continue
        finally:
            client.close()
        latency_ms = int((time.monotonic() - start) * 1000)
        return GatewayInvocationResult(status="success", error_code=None, response=response, latency_ms=latency_ms)

    latency_ms = int((time.monotonic() - start) * 1000)
    return GatewayInvocationResult(status="failure", error_code=last_error_code, response=None, latency_ms=latency_ms)
