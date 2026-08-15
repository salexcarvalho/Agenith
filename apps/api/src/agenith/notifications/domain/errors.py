"""Domain errors for Notification Center & Email (feature 017)."""
from __future__ import annotations


class CategoryNotConfigurable(Exception):
    """Raised when attempting to set a preference for a security-sensitive category (FR-011)."""


class NotificationNotFound(Exception):
    pass


class DeviceRegistrationNotFound(Exception):
    """Raised when a device registration does not exist, or belongs to a different user (feature 020)."""
