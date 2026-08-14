from __future__ import annotations

import hashlib
import secrets


def generate_token() -> tuple[str, str]:
    """Return (raw_token, token_hash). Only the hash is ever persisted (FR-017)."""
    raw_token = secrets.token_urlsafe(32)
    token_hash = hash_token(raw_token)
    return raw_token, token_hash


def hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
