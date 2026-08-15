"""Fractional-position (lexicographic rank string) ordering (feature 007, research.md Decision 1).

Shared by Task-in-column, Column-in-board, and checklist-item ordering. Moving one item
only ever touches that item's own row: its new rank is computed as a value strictly
between its neighbors, avoiding the resequencing-conflict surface a plain integer
position would create under concurrent moves (FR-009).
"""

from __future__ import annotations

_ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz"
_BASE = len(_ALPHABET)


def rank_between(lower: str | None, upper: str | None) -> str:
    """Return a rank string strictly between `lower` and `upper`, lexicographically.

    `lower=None` is treated as -infinity (start of the ordering); `upper=None` is
    treated as +infinity (end of the ordering). Calling with both `None` produces a
    reasonable starting rank for the very first item.
    """
    lower = lower or ""
    upper = upper or ""
    result: list[str] = []
    i = 0
    while True:
        lower_val = _ALPHABET.index(lower[i]) if i < len(lower) else 0
        upper_val = _ALPHABET.index(upper[i]) if i < len(upper) else _BASE
        if lower_val + 1 < upper_val:
            mid = (lower_val + upper_val) // 2
            result.append(_ALPHABET[mid])
            return "".join(result)
        result.append(_ALPHABET[lower_val])
        i += 1
