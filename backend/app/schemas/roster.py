from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.roster import Roster
from app.models.roster_entry import RosterEntry
from app.models.roster_entry import Assignment


class RosterGenerateRequest(BaseModel):
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2000, le=2200)
    created_by: str = "system"


class RosterEntryUpdateRequest(BaseModel):
    working_status: Literal["working", "weekly_off", "leave", "comp_off", "public_holiday", "unavailable"]
    assignments: list[Assignment] = Field(default_factory=list)
    modification_reason: str = Field(min_length=3)
    expected_updated_at: datetime | None = None


class RosterAdjustmentRequest(BaseModel):
    affected_dates: list[date] = Field(min_length=1)
    reason: str = Field(min_length=3)


class RosterApprovalRequest(BaseModel):
    manager_id: str = Field(min_length=1)


class RosterRejectionRequest(BaseModel):
    manager_id: str = Field(min_length=1)
    reason: str = Field(min_length=3)


RosterRead = Roster
RosterEntryRead = RosterEntry
