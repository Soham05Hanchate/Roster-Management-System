from typing import Literal

from app.models.common import EntityDocument


class Brand(EntityDocument):
    brand_id: str
    brand_name: str
    description: str = ""
    holiday_calendar_id: str = "INDIA"
    status: Literal["active", "inactive"] = "active"
