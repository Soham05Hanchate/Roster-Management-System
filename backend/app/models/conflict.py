from datetime import date as CalendarDate
from typing import Literal

from pydantic import Field

from app.models.common import EntityDocument


class Conflict(EntityDocument):
    conflict_id: str
    roster_id: str
    conflict_type: str
    severity: Literal["Critical", "Warning", "Information"] = "Critical"
    date: CalendarDate | None = None
    employee_id: str | None = None
    brand_id: str | None = None
    process_id: str | None = None
    required_staffing: int | None = None
    available_staffing: int | None = None
    shortage: int | None = None
    explanation: str
    status: Literal["Open", "Auto-resolved", "Pending Approval", "Manually Resolved", "Rejected", "Escalated"] = "Open"
    recommendations: list[dict] = Field(default_factory=list)
    resolution_roster_id: str | None = None
    resolved_at: str | None = None
