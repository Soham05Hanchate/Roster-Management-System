"""Conflict recommendations and proposal orchestration."""

from app.core.exceptions import InvalidReferenceError
from app.services.recommendations.recommendation_engine import recommend
from collections import defaultdict


class ConflictManager:
    def __init__(self, repositories: dict[str, object], roster_manager):
        self.repositories = repositories
        self.roster_manager = roster_manager

    def recommendations(self, conflict_id: str) -> dict:
        conflict = self.repositories["conflicts"].get(conflict_id)
        if not conflict.get("date") or not conflict.get("brand_id") or not conflict.get("process_id"):
            raise InvalidReferenceError("Conflict needs a date, brand, and process before candidates can be retrieved.")
        from app.services.roster.input_builder import as_date
        roster = self.repositories["rosters"].get(conflict["roster_id"])
        problem = self.roster_manager.input_builder.build(roster["year"], roster["month"])
        rule = next((x for x in problem["rules"] if x["brand_id"] == conflict["brand_id"] and x["process_id"] == conflict["process_id"]), {})
        employee = next((x for x in problem["employees"] if x["employee_id"] == conflict.get("employee_id")), None)
        workload_totals = defaultdict(int)
        for entry in self.repositories["roster-entries"].list_for_roster(conflict["roster_id"]):
            workload_totals[entry["employee_id"]] += entry.get("workload", 0)
        result = recommend(self.repositories, conflict["brand_id"], conflict["process_id"], as_date(conflict["date"]),
                           required_units=rule.get("workload_per_assignment", 1), affected_pod_id=employee.get("pod_id") if employee else None,
                           monthly_workloads=dict(workload_totals), exclude_employee_id=conflict.get("employee_id"),
                           shift_id=rule.get("shift_id"))
        self.repositories["conflicts"].update(conflict_id, {"recommendations": result["candidates"]})
        return result

    def propose_resolution(self, conflict_id: str) -> dict:
        conflict = self.repositories["conflicts"].get(conflict_id)
        if not conflict.get("date"):
            raise InvalidReferenceError("Conflict has no affected date for targeted re-optimization.")
        result = self.roster_manager.adjust(conflict["roster_id"], [conflict["date"]], conflict["explanation"])
        if result["solver_status"] in {"OPTIMAL", "FEASIBLE"} and result["roster"].get("status") == "Validated":
            self.repositories["conflicts"].update(conflict_id, {"status": "Pending Approval", "resolution_roster_id": result["roster"]["roster_id"]})
        before = self.repositories["roster-entries"].list_for_roster(conflict["roster_id"])
        after = result["entries"]
        before_assignments = {(x["employee_id"], str(x["date"])[:10], a["brand_id"], a["process_id"])
                              for x in before for a in x.get("assignments", [])}
        after_assignments = {(x["employee_id"], str(x["date"])[:10], a["brand_id"], a["process_id"])
                             for x in after for a in x.get("assignments", [])}
        result["comparison"] = {"added_assignments": [dict(employee_id=e, date=d, brand_id=b, process_id=p) for e, d, b, p in sorted(after_assignments - before_assignments)],
                                "removed_assignments": [dict(employee_id=e, date=d, brand_id=b, process_id=p) for e, d, b, p in sorted(before_assignments - after_assignments)],
                                "unaffected_assignment_count": len(before_assignments & after_assignments),
                                "resolution_status": "pending approval" if result["roster"].get("status") == "Validated" else "unresolved"}
        result.pop("entries", None)
        return result
