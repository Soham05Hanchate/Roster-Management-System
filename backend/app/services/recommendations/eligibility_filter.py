"""Remove candidates who are blocked or have no remaining daily capacity."""

from app.services.roster.input_builder import as_date
from app.services.roster.solver import is_blocked


def filter_candidates(repositories: dict[str, object], candidates: list[dict], day, required_units: int = 1,
                      exclude_employee_id: str | None = None, brand_id: str | None = None, process_id: str | None = None):
    excluded = {}
    availability = repositories["availability"].list()
    entries = repositories["roster-entries"].list()
    eligible = []
    for candidate in candidates:
        employee = candidate["employee"]
        employee_id = employee["employee_id"]
        if employee_id == exclude_employee_id:
            excluded[employee_id] = "This employee is the affected resource."
            continue
        blocked = [x for x in availability if x["employee_id"] == employee_id and as_date(x["date"]) == day and is_blocked(x)]
        if blocked:
            excluded[employee_id] = f"Blocked by {blocked[0]['availability_type']} on {day.isoformat()}"
            continue
        current = next((x for x in entries if x["employee_id"] == employee_id and as_date(x["date"]) == day), None)
        if current and any(a.get("brand_id") == brand_id and a.get("process_id") == process_id for a in current.get("assignments", [])):
            excluded[employee_id] = "Employee already covers this brand and process on the affected date."
            continue
        used = current.get("workload", 0) if current else 0
        remaining = employee.get("daily_capacity", 0) - used
        allocation_remaining = candidate["allocation"].get("daily_capacity", employee.get("daily_capacity", 0)) - used
        if min(remaining, allocation_remaining) < required_units:
            excluded[employee_id] = f"Only {max(0, min(remaining, allocation_remaining))} workload units remain"
            continue
        eligible.append({**candidate, "remaining_capacity": max(0, min(remaining, allocation_remaining))})
    return eligible, excluded
