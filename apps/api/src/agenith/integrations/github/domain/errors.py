"""Domain errors for GitHub Integration (feature 016)."""
from __future__ import annotations


class NoActiveConnection(Exception):
    pass


class NoRepositoryLinked(Exception):
    pass


class DuplicateIssueLink(Exception):
    pass


class GithubCallFailed(Exception):
    """Normalized GitHub API failure (FR-011). Never carries the raw credential value."""

    def __init__(self, error_code: str) -> None:
        super().__init__(error_code)
        self.error_code = error_code
