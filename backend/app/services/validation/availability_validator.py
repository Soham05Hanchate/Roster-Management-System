"""Independent availability and assignment eligibility checks."""

from app.services.roster.input_builder import as_date
from app.services.roster.solver import is_blocked


def validate_availability(problem: dict, entries: list[dict]) -> list[dict]:
    blocked = {(x["employee_id"], as_date(x["date"])): x for x in problem["availability"] if is_blocked(x)}
    employees = {x["employee_id"] for x in problem["employees"]}
    findings = []
    for entry in entries:
        employee_id, day = entry["employee_id"], as_date(entry["date"])
        assignments = entry.get("assignments", [])
        if assignments and (employee_id, day) in blocked:
            record = blocked[(employee_id, day)]
            for assignment in assignments:
                findings.append({"conflict_type": "availability_violation", "severity": "Critical", "date": day,
                                 "employee_id": employee_id, "brand_id": assignment["brand_id"],
                                 "process_id": assignment["process_id"],
                                 "explanation": f"Employee is scheduled during {record['availability_type']} for {assignment['brand_id']}/{assignment['process_id']}."})
        for assignment in assignments:
            eligible = any(x["employee_id"] == employee_id and x["brand_id"] == assignment["brand_id"]
                           and assignment["process_id"] in x["process_ids"] and x.get("status") == "active"
                           and (not x.get("compatible_shift_ids") or assignment.get("shift_id") in x["compatible_shift_ids"])
                           and x.get("approved", True) and as_date(x["effective_from"]) <= day
                           and (as_date(x.get("effective_to")) is None or day <= as_date(x["effective_to"]))
                           for x in problem["allocations"])
            if not eligible:
                findings.append({"conflict_type": "ineligible_assignment", "severity": "Critical", "date": day,
                                 "employee_id": employee_id, "brand_id": assignment["brand_id"], "process_id": assignment["process_id"],
                                 "explanation": "Employee has no active approved allocation for this brand and process."})
        if employee_id not in employees:
            findings.append({"conflict_type": "unknown_employee", "severity": "Critical", "date": day,
                             "employee_id": employee_id, "explanation": "Roster entry refers to an inactive or unknown employee."})
    return findings
