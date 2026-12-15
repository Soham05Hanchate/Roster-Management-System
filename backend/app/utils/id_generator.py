"""Business identifier helpers for new persisted records."""

from uuid import uuid4


def new_business_id(prefix: str) -> str:
    """Create a URL-safe business identifier with a caller-selected prefix."""
    return f"{prefix}{uuid4().hex[:12].upper()}"
