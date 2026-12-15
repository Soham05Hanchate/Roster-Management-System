from datetime import date

from pydantic import Field

from app.models.common import EntityDocument


class Holiday(EntityDocument):
    holiday_id: str
    holiday_name: str
    date: date
    holiday_calendar_id: str = "INDIA"
    applicable_brand_ids: list[str] = Field(default_factory=list)
