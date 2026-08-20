"""Static provider registry: identifiers and key-format validation only (feature 010).

research.md Decision 2 — no live connectivity check against any provider. Format validation
is purely structural (regex), deferring actual key validity to 011's gateway invocation.
Constitution VII: adding a new provider means adding an entry here, not touching existing ones.
"""
from __future__ import annotations

import re

SUPPORTED_PROVIDERS: frozenset[str] = frozenset({"openai", "anthropic", "google", "nvidia", "openrouter"})

_KEY_FORMAT_PATTERNS: dict[str, re.Pattern[str]] = {
    "openai": re.compile(r"^sk-[A-Za-z0-9_-]{20,}$"),
    "anthropic": re.compile(r"^sk-ant-[A-Za-z0-9_-]{20,}$"),
    "google": re.compile(r"^AIza[A-Za-z0-9_-]{35}$"),
    "nvidia": re.compile(r"^nvapi-[A-Za-z0-9_-]{20,}$"),
    # feature 038: OpenRouter keys are sk-or-... (OpenAI-compatible API surface)
    "openrouter": re.compile(r"^sk-or-[A-Za-z0-9_-]{20,}$"),
}


def is_supported_provider(provider: str) -> bool:
    return provider in SUPPORTED_PROVIDERS


def validate_key_format(provider: str, api_key: str) -> bool:
    """Structural format check only — never a live API call (research.md Decision 2)."""
    pattern = _KEY_FORMAT_PATTERNS.get(provider)
    if pattern is None:
        return False
    return bool(pattern.match(api_key))
