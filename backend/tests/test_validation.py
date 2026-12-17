from datetime import date

from app.services.validation.validator import validate_roster
from tests.test_scheduler import build_problem


def test_independent_validator_accepts_valid_weekday_roster():
    problem = build_problem()
    entries = []
    for day in problem["dates"]:
        assignments = [] if day.weekday() >= 5 else [{"brand_id": "BR001", "process_id": "CS", "workload_units": 1}]
        entries.append({"roster_entry_id": f"E-{day}", "roster_id": "ROS1", "employee_id": "EMP001", "date": day,
                        "working_status": "working" if assignments else "weekly_off", "assignments": assignments,
                        "workload": len(assignments)})
    assert validate_roster(problem, entries) == []


def test_independent_validator_finds_leave_and_coverage_conflicts():
    problem = build_problem(availability=[{"availability_id": "AV1", "employee_id": "EMP001", "date": date(2027, 6, 8),
                                          "availability_type": "comp_off", "approval_status": "approved"}])
    entries = [{"roster_entry_id": "E", "roster_id": "ROS1", "employee_id": "EMP001", "date": date(2027, 6, 8),
                "working_status": "working", "assignments": [{"brand_id": "BR001", "process_id": "CS", "workload_units": 1}], "workload": 1}]
    findings = validate_roster(problem, entries)
    kinds = {item["conflict_type"] for item in findings}
    assert "availability_violation" in kinds
    assert "coverage_shortage" in kinds
