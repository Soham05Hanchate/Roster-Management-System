from typing import Literal

from app.models.common import EntityDocument


class Pod(EntityDocument):
    pod_id: str
    pod_name: str
    # Nullable only during setup so the pod can be created before its first employee.
    pod_lead_employee_id: str | None = None
    description: str = ""
    status: Literal["active", "inactive"] = "active"
