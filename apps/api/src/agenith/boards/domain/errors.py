"""Domain errors for Boards/Columns (feature 007)."""


class BoardDomainError(Exception):
    """Base error for Board/Column domain violations."""


class BoardNotFound(BoardDomainError):
    """Requested Board does not exist."""


class BoardNameInvalid(BoardDomainError):
    """Board name is empty or exceeds the maximum length."""


class ColumnNotFound(BoardDomainError):
    """Requested Column does not exist, or does not belong to the given Board."""


class ColumnHasTasks(BoardDomainError):
    """Column cannot be deleted while it still contains one or more Tasks (FR-004)."""

    def __init__(self, task_count: int):
        self.task_count = task_count
        super().__init__(f"Column has {task_count} Task(s); deletion blocked")
