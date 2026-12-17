"""Coordinate normalized input, demand generation, solving, and draft row construction."""

from collections import defaultdict

from app.services.roster.input_builder import RosterInputBuilder, as_date
from app.services.roster.solver import RosterSolver


class RosterGenerator:
    def __init__(self, repositories: dict[str, object], time_limit_seconds: int = 20):
        self.repositories = repositories
        self.input_builder = RosterInputBuilder(repositories)
        self.solver = RosterSolver(time_limit_seconds)

    def generate(self, year: int, month: int, frozen_assignments=None, frozen_work=None) -> dict:
        problem = self.input_builder.build(year, month)
        if not problem["employees"]:
            return {"problem": problem, "status": "INFEASIBLE", "assignments": [],
                    "diagnostics": [{"reason": "No active employees are available for roster generation."}]}
        if not problem["rules"]:
            return {"problem": problem, "status": "INFEASIBLE", "assignments": [],
                    "diagnostics": [{"reason": "No effective brand-process working rules are configured for this month."}]}
        result = self.solver.solve(problem, frozen_assignments=frozen_assignments, frozen_work=frozen_work)
        return {"problem": problem, **result}

    @staticmethod
    def make_entries(problem: dict, roster_id: str, assignments: list[dict]) -> list[dict]:
        by_employee_day = defaultdict(list)
        for item in assignments:
            by_employee_day[(item["employee_id"], as_date(item["date"]))].append({
                "brand_id": item["brand_id"], "process_id": item["process_id"], "workload_units": item["workload_units"],
                "shift_id": item.get("shift_id"),
            })
        blocked_by_employee_day = {}
        allocated_employee_ids = {item["employee_id"] for item in problem["allocations"]}
        for item in problem["availability"]:
            if item.get("approval_status") == "rejected":
                continue
            blocked_by_employee_day[(item["employee_id"], as_date(item["date"]))] = item
        holidays_by_date = defaultdict(list)
        for holiday in problem["holidays"]:
            holidays_by_date[as_date(holiday["date"])].append(holiday)
        rows = []
        for employee in problem["employees"]:
            for day in problem["dates"]:
                allocated = by_employee_day[(employee["employee_id"], day)]
                record = blocked_by_employee_day.get((employee["employee_id"], day))
                day_flags = []
                if employee["employee_id"] not in allocated_employee_ids:
                    day_flags.append("unallocated")
                if record:
                    day_flags.append("planned_leave_pending" if record["availability_type"] == "planned_leave" and record.get("approval_status") == "pending" else record["availability_type"])
                applicable_holiday = any(not x.get("applicable_brand_ids") or any(a["brand_id"] in x["applicable_brand_ids"] for a in problem["allocations"] if a["employee_id"] == employee["employee_id"]) for x in holidays_by_date[day])
                if applicable_holiday:
                    day_flags.append("public_holiday")
                if allocated:
                    status = "working"
                elif record:
                    status = {"planned_leave": "leave", "approved_leave": "leave", "comp_off": "comp_off",
                              "weekly_off": "weekly_off", "unavailable": "unavailable"}.get(record["availability_type"], "unavailable")
                elif applicable_holiday:
                    status = "public_holiday"
                else:
                    status = "weekly_off"
                rows.append({"roster_entry_id": f"{roster_id}-{employee['employee_id']}-{day.isoformat()}", "roster_id": roster_id,
                             "employee_id": employee["employee_id"], "date": day, "working_status": status,
                             "assignments": allocated, "day_flags": day_flags, "workload": sum(x["workload_units"] for x in allocated),
                             "modified_manually": False, "modification_reason": None})
        return rows
