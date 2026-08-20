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


class IdeaNotApproved(IdeaDomainError):
    """Specification actions require the Idea to be in APPROVED state (030 FR-001)."""

    def __init__(self, state: str):
        super().__init__(f"Idea is {state}, not APPROVED")
        self.state = state


class DraftGenerationRunning(IdeaDomainError):
    """A specification draft is already being generated for this Idea (030 FR-005)."""


class SpecificationNotFound(IdeaDomainError):
    """Requested SpecificationVersion does not exist (or not on this Idea)."""


class SpecificationImmutable(IdeaDomainError):
    """Current/superseded specifications reject edits (030 FR-009) — create a new draft."""


class SpecificationNotDraft(IdeaDomainError):
    """The action (approve/discard) requires `draft` status."""


class UnknownSpecificationSection(IdeaDomainError):
    """The section key is not one of the nine fixed keys (030 FR-004)."""


class InvalidSpecificationOutput(IdeaDomainError):
    """Model output failed strict 9-section validation — no partial draft (030 FR-004)."""


class NoModelConfiguredForIdea(IdeaDomainError):
    """The Workspace has no enabled model (030, mirrors 029 FR-016)."""
