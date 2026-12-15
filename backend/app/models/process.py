from typing import Literal

from app.models.common import EntityDocument


class Process(EntityDocument):
    process_id: str
    process_name: str
    description: str = ""
    status: Literal["active", "inactive"] = "active"
