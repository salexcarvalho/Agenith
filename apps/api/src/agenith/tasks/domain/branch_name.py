"""Canonical branch-name suggestion for a Task (feature 032, US2).

`feature/<first-8-hex-of-task-id>-<slug-of-title>` — deterministic, derived, never
stored. The ref keeps it unique and machine-matchable (033's inbound sync matches on
it); the slug keeps it human-readable. Domain-pure (Constitution VII).
"""
from __future__ import annotations

import re
import unicodedata
import uuid

_SLUG_MAX = 40


def _slugify(title: str) -> str:
    ascii_title = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode("ascii")
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_title.lower()).strip("-")
    return slug[:_SLUG_MAX].rstrip("-")


def branch_suggestion(task_id: uuid.UUID, title: str) -> str:
    ref = task_id.hex[:8]
    slug = _slugify(title)
    return f"feature/{ref}-{slug}" if slug else f"feature/{ref}"
