from datetime import date
from typing import Literal

from app.models.common import EntityDocument


class Availability(EntityDocument):
    availability_id: str
    employee_id: str
    date: date
    availability_type: Literal["planned_leave", "approved_leave", "comp_off", "unavailable", "weekly_off"]
    approval_status: Literal["pending", "approved", "rejected", "not_required"] = "not_required"
    reason: str = ""
