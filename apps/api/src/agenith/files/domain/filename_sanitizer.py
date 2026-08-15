"""Derives a safe storage-key filename segment from an arbitrary original filename (FR-004).

Standard-library only (research.md Decision 6). Never mutates the caller's `original_filename` —
that value is preserved separately for display.
"""

from __future__ import annotations

import re
import unicodedata

_UNSAFE_CHARS = re.compile(r"[^A-Za-z0-9._-]+")
_FALLBACK_NAME = "file"
_MAX_LENGTH = 200


def sanitize_filename(original_filename: str) -> str:
    # Strip any path components — only the basename may end up in the storage key.
    name = original_filename.replace("\\", "/").rsplit("/", 1)[-1]

    # Normalize unicode, drop control characters.
    name = unicodedata.normalize("NFKD", name)
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C")

    # Collapse anything outside a conservative safe set to a single underscore.
    name = _UNSAFE_CHARS.sub("_", name).strip("._")

    if not name:
        name = _FALLBACK_NAME

    return name[:_MAX_LENGTH]
