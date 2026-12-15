from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.models.common import EntityDocument


class WeeklyOffPolicy(BaseModel):
    model_config = ConfigDict(extra="forbid")
    type: Literal["fixed", "rotational"] = "rotational"
    required_off_days: int = Field(default=1, ge=0, le=7)
    preferred_days: list[str] = Field(default_factory=list)


class Employee(EntityDocument):
    employee_id: str
    name: str
    email: str
    pod_id: str
    role: str = "Associate"
    employment_status: Literal["active", "inactive"] = "active"
    daily_capacity: int = Field(default=3, ge=1)
    weekly_working_days: int = Field(default=6, ge=0, le=7)
    weekly_off_policy: WeeklyOffPolicy = Field(default_factory=WeeklyOffPolicy)
    skills: list[str] = Field(default_factory=list)
