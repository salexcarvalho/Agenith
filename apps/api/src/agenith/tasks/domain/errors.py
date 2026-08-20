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

class NoCurrentSpecification(TaskDomainError):
    """The Idea has no current Specification to generate a plan from (031 FR-001)."""


class PlanGenerationRunning(TaskDomainError):
    """A plan is already being generated for this Specification (031 FR-004)."""


class PlanNotFound(TaskDomainError):
    """Requested TaskPlan does not exist (or not in this project)."""


class PlanNotProposed(TaskDomainError):
    """The action requires the plan to be in `proposed` status."""


class PlanEntryNotFound(TaskDomainError):
    """Requested TaskPlanEntry does not exist (or not on this plan)."""


class InvalidPlanTarget(TaskDomainError):
    """The chosen board/column does not exist or does not belong to this project (031 FR-008)."""


class InvalidPlanOutput(TaskDomainError):
    """Model output failed strict validation — no partial plan (031 FR-002)."""
