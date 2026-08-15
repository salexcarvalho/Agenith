"""Domain errors for SpecKit Product Integration (feature 015)."""
from __future__ import annotations


class ContentNotApproved(Exception):
    """Raised when a context assembly request references a non-approved Idea (FR-002)."""


class ContextAlreadySubmitted(Exception):
    """Raised when amending a context already submitted for export (FR-003/Edge Cases)."""


class ContextNotFound(Exception):
    pass


class SuggestionNotFound(Exception):
    pass


class ExportNotFound(Exception):
    pass


class ExportNotApproved(Exception):
    """Raised when attempting to read/produce a finalized export before its approval resolves."""
