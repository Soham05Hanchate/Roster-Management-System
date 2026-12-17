"""Build a normalized, database-independent scheduling problem for one month."""

from calendar import monthrange
from datetime import date, datetime


def as_date(value) -> date | None:
    if value is None:
        return None
    return value.date() if isinstance(value, datetime) else value if isinstance(value, date) else date.fromisoformat(value)


class RosterInputBuilder:
    def __init__(self, repositories: dict[str, object]):
        self.repositories = repositories

    def build(self, year: int, month: int) -> dict:
        start = date(year, month, 1)
        end = date(year, month, monthrange(year, month)[1])
        employees = [x for x in self.repositories["employees"].list() if x.get("employment_status") == "active"]
        employee_ids = {x["employee_id"] for x in employees}
        allocations = [x for x in self.repositories["allocations"].list() if x.get("status") == "active" and x.get("approved", True) and x["employee_id"] in employee_ids]
        rules = [x for x in self.repositories["working-rules"].list() if as_date(x["effective_from"]) <= end and (as_date(x.get("effective_to")) is None or as_date(x["effective_to"]) >= start)]
        availability = [x for x in self.repositories["availability"].list() if as_date(x["date"]) and start <= as_date(x["date"]) <= end]
        holidays = [x for x in self.repositories["holidays"].list() if start <= as_date(x["date"]) <= end]
        return {
            "year": year, "month": month, "start": start, "end": end,
            "dates": [date(year, month, day) for day in range(1, end.day + 1)],
            "employees": employees, "allocations": allocations, "rules": rules,
            "availability": availability, "holidays": holidays,
        }
