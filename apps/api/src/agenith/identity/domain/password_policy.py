from __future__ import annotations

import re

MIN_LENGTH = 8

_UPPER = re.compile(r"[A-Z]")
_LOWER = re.compile(r"[a-z]")
_NUMBER = re.compile(r"[0-9]")
_SYMBOL = re.compile(r"[^A-Za-z0-9]")


def validate_password(password: str) -> list[str]:
    """Return the list of violated rule names; empty list means the password is valid."""
    violations: list[str] = []
    if len(password) < MIN_LENGTH:
        violations.append("min_length_8")
    if not _UPPER.search(password):
        violations.append("uppercase_required")
    if not _LOWER.search(password):
        violations.append("lowercase_required")
    if not _NUMBER.search(password):
        violations.append("number_required")
    if not _SYMBOL.search(password):
        violations.append("symbol_required")
    return violations
