"""Organization domain errors (framework-free)."""


class OrganizationError(Exception):
    """Base class for organization-related errors."""



class OrganizationNotFound(OrganizationError):
    """Raised when an organization does not exist."""



class OrganizationNameInvalid(OrganizationError):
    """Raised when an organization name is invalid."""

