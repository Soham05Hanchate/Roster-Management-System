from datetime import date
from typing import Literal

from pydantic import Field, model_validator

from app.models.common import EntityDocument


class Allocation(EntityDocument):
    allocation_id: str
    employee_id: str
    brand_id: str
    process_ids: list[str] = Field(min_length=1)
    compatible_shift_ids: list[str] = Field(default_factory=list)
    effective_from: date
    effective_to: date | None = None
    daily_capacity: int = Field(default=3, ge=1)
    priority: int = Field(default=1, ge=1)
    status: Literal["active", "inactive", "pending"] = "active"
    approved: bool = True

    @model_validator(mode="after")
    def validate_dates(self):
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("effective_to must be on or after effective_from")
        return self
