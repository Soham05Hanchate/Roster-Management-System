"""Application exceptions mapped to structured HTTP responses."""


class NotFoundError(Exception):
    """Requested business entity does not exist."""


class DuplicateEntityError(Exception):
    """A unique business identifier is already in use."""


class InvalidReferenceError(Exception):
    """An entity references a missing related record."""


class DatabaseUnavailableError(Exception):
    """Database access is unavailable."""


class ConcurrentUpdateError(Exception):
    """A record changed after the client read it."""
