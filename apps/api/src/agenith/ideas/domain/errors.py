"""Domain errors for the Idea lifecycle (feature 006)."""


class IdeaDomainError(Exception):
    """Base error for Idea domain violations."""


class IdeaNotFound(IdeaDomainError):
    """Requested Idea does not exist."""


class IdeaTitleInvalid(IdeaDomainError):
    """Idea title is empty or exceeds the maximum length."""


class InvalidTransition(IdeaDomainError):
    """Requested (from_state, to_state) pair is not a valid edge in the lifecycle graph."""


class TerminalStateImmutable(IdeaDomainError):
    """Idea is already in a terminal state (DONE/REJECTED/ARCHIVED); no further transitions."""


class ConcurrentTransitionConflict(IdeaDomainError):
    """A concurrent transition already changed the Idea's state (FR-012 optimistic concurrency)."""


class CommentNotFound(IdeaDomainError):
    """Requested IdeaComment does not exist."""


class NotCommentAuthor(IdeaDomainError):
    """Caller is not the author of the comment they are trying to edit/delete."""
