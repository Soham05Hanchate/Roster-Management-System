from datetime import date
from typing import Literal

from pydantic import Field

from app.models.common import EntityDocument


class Assignment(EntityDocument):
    brand_id: str
    process_id: str
    workload_units: int = Field(default=1, ge=1)


class RosterEntry(EntityDocument):
    roster_entry_id: str
    roster_id: str
    employee_id: str
    date: date
    working_status: Literal["working", "weekly_off", "leave", "comp_off", "public_holiday", "unavailable"]
    assignments: list[Assignment] = Field(default_factory=list)
    workload: int = Field(default=0, ge=0)
    modified_manually: bool = False
    modification_reason: str | None = None
