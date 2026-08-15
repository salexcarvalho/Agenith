"""Domain errors for File uploads/downloads (feature 008)."""


class FileDomainError(Exception):
    """Base error for File domain violations."""


class FileTooLarge(FileDomainError):
    """Requested/actual size exceeds the configured global maximum (FR-003)."""


class DisallowedContentType(FileDomainError):
    """Content type is not in the configured allow-list (FR-003)."""


class FileNotFound(FileDomainError):
    """Requested FileAttachment does not exist."""
