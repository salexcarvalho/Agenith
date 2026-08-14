"""Project domain errors (framework-free)."""


class ProjectError(Exception):
    """Base class for project-related errors."""



class ProjectNotFound(ProjectError):
    """Raised when a project does not exist."""



class InvalidVisibility(ProjectError):
    """Raised when an invalid visibility value is provided."""

