"""Common persisted fields for MongoDB documents."""

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EntityDocument(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)
