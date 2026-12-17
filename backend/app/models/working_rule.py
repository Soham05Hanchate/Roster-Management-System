from datetime import date, time

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.common import EntityDocument


class SpecialDateOverride(BaseModel):
    model_config = ConfigDict(extra="forbid")
    date: date
    operating: bool | None = None
    minimum_staffing: int | None = Field(default=None, ge=0)
    maximum_staffing: int | None = Field(default=None, ge=0)


class WorkingRule(EntityDocument):
    rule_id: str
    brand_id: str
    process_id: str
    shift_id: str | None = None
    shift_start: time | None = None
    shift_end: time | None = None
    operating_days: list[int] = Field(default_factory=lambda: list(range(7)), description="ISO weekdays: Monday=0, Sunday=6")
    works_on_public_holidays: bool = False
    minimum_staffing: int = Field(default=1, ge=0)
    maximum_staffing: int | None = Field(default=None, ge=0)
    workload_per_assignment: int = Field(default=1, ge=1)
    effective_from: date
    effective_to: date | None = None
    special_date_overrides: list[SpecialDateOverride] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_rule(self):
        if any(day not in range(7) for day in self.operating_days):
            raise ValueError("operating_days values must be between 0 and 6")
        if self.effective_to and self.effective_to < self.effective_from:
            raise ValueError("effective_to must be on or after effective_from")
        if self.maximum_staffing is not None and self.maximum_staffing < self.minimum_staffing:
            raise ValueError("maximum_staffing must be at least minimum_staffing")
        if (self.shift_start is None) != (self.shift_end is None):
            raise ValueError("shift_start and shift_end must both be set or both be empty")
        if self.shift_start is not None and self.shift_start >= self.shift_end:
            raise ValueError("shift_end must be later than shift_start; overnight shifts are not modeled")
        return self
