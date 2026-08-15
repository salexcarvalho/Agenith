"""Fernet-based encryption for AI provider credentials at rest (feature 010, research.md Decision 1).

The encryption key is sourced from application config (Settings.AI_CREDENTIAL_ENCRYPTION_KEY),
never stored alongside the encrypted data. Symmetric+authenticated (AES-128-CBC + HMAC) — the
stored value must be decryptable for 011's gateway to use it, unlike password hashing.
"""
from __future__ import annotations

from cryptography.fernet import Fernet


class CredentialCipher:
    def __init__(self, encryption_key: str) -> None:
        self._fernet = Fernet(encryption_key.encode())

    def encrypt(self, plaintext: str) -> bytes:
        return self._fernet.encrypt(plaintext.encode())

    def decrypt(self, ciphertext: bytes) -> str:
        return self._fernet.decrypt(ciphertext).decode()


def mask(value: str) -> str:
    """Last-4-chars display mask (FR-003) — never derivable back to the full value."""
    if len(value) <= 4:
        return "*" * len(value)
    return "*" * (len(value) - 4) + value[-4:]
