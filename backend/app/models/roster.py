from typing import Literal

from pydantic import Field

from app.models.common import EntityDocument


class Roster(EntityDocument):
    roster_id: str
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2200)
    status: Literal["Draft", "Validated", "Pending Approval", "Published", "Archived"] = "Draft"
    solver_status: str | None = None
    generation_version: int = 1
    generated_at: str | None = None
    created_by: str = "system"
    approved_by: str | None = None
    published_at: str | None = None
    parent_roster_id: str | None = None
    adjustment_reason: str | None = None
    rejection_reason: str | None = None
