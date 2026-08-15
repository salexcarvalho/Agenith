"""Shared HTTP client factory for outbound provider calls (feature 011).

A fresh `httpx.Client` per invocation, never a module-level singleton reused across
requests carrying an Authorization header — the decrypted credential must never live on a
shared/reused client instance (see domain/gateway.py for where it's injected and discarded).
"""
from __future__ import annotations

import httpx

DEFAULT_TIMEOUT_SECONDS = 30.0


def build_http_client(timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS, transport: httpx.BaseTransport | None = None) -> httpx.Client:
    return httpx.Client(timeout=timeout_seconds, transport=transport)
