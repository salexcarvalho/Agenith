"""Domain errors for Tasks (feature 007)."""


class TaskDomainError(Exception):
    """Base error for Task domain violations."""


class TaskNotFound(TaskDomainError):
    """Requested Task does not exist."""


class TaskTitleInvalid(TaskDomainError):
    """Task title is empty or exceeds the maximum length."""


class ChecklistItemNotFound(TaskDomainError):
    """Requested TaskChecklistItem does not exist."""


class CommentNotFound(TaskDomainError):
    """Requested TaskComment does not exist."""


class NotCommentAuthor(TaskDomainError):
    """Caller is not the author of the comment they are trying to edit/delete."""


class WipLimitExceeded(TaskDomainError):
    """Target Column's WIP limit is already at capacity (FR-008)."""

    def __init__(self, limit: int):
        self.limit = limit
        super().__init__(f"Column WIP limit ({limit}) already at capacity")


class StalePosition(TaskDomainError):
    """A concurrent move already changed the Task's column/position (FR-009)."""


class DependencyCycle(TaskDomainError):
    """Declaring this dependency would create a cycle in the Project's dependency graph (FR-012)."""


class CrossProjectIdeaLink(TaskDomainError):
    """Task's `idea_id` references an Idea in a different Project (FR-014)."""


class InvalidSchedule(TaskDomainError):
    """Feature 034 — start_date after due_date, or non-positive estimate."""
