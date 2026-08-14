"""Workspace domain errors (framework-free)."""


class WorkspaceError(Exception):
    """Base class for workspace-related errors."""



class WorkspaceNotFound(WorkspaceError):
    """Raised when a workspace does not exist."""



class WorkspaceHasActiveProjects(WorkspaceError):
    """Raised when attempting to archive a workspace with active projects.

    This is a 409 Conflict error per FR-006.
    """

    def __init__(self, active_project_count: int):
        self.active_project_count = active_project_count
        super().__init__(
            f"Cannot archive workspace with {active_project_count} active project(s)"
        )
