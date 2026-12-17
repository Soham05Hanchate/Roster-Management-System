from datetime import date

from app.services.roster.solver import RosterSolver


def build_problem(operating_days=None, employees=None, rules=None, allocations=None, availability=None):
    staff = employees or [{"employee_id": "EMP001", "employment_status": "active", "daily_capacity": 3,
                           "weekly_working_days": 6, "weekly_off_policy": {"type": "rotational", "required_off_days": 1, "preferred_days": []}}]
    rule_rows = rules or [{"rule_id": "WR1", "brand_id": "BR001", "process_id": "CS", "operating_days": operating_days or [0, 1, 2, 3, 4],
                           "minimum_staffing": 1, "maximum_staffing": 1, "workload_per_assignment": 1,
                           "effective_from": date(2027, 6, 1), "effective_to": None, "special_date_overrides": []}]
    allocation_rows = allocations or [{"allocation_id": f"AL{item['employee_id']}", "employee_id": item["employee_id"], "brand_id": "BR001",
                                       "process_ids": ["CS"], "effective_from": date(2027, 1, 1), "effective_to": None,
                                       "daily_capacity": 3, "status": "active", "approved": True} for item in staff]
    return {"year": 2027, "month": 6, "start": date(2027, 6, 1), "end": date(2027, 6, 30),
            "dates": [date(2027, 6, day) for day in range(1, 31)], "employees": staff,
            "allocations": allocation_rows, "rules": rule_rows, "availability": availability or [], "holidays": []}


def test_solver_generates_feasible_weekday_roster():
    result = RosterSolver(time_limit_seconds=5).solve(build_problem())
    assert result["status"] in {"OPTIMAL", "FEASIBLE"}
    assert len(result["assignments"]) == 22


def test_solver_reports_exact_shortage_for_approved_leave():
    problem = build_problem(availability=[{"availability_id": "AV1", "employee_id": "EMP001", "date": date(2027, 6, 8),
                                          "availability_type": "approved_leave", "approval_status": "approved"}])
    result = RosterSolver(time_limit_seconds=5).solve(problem)
    assert result["status"] == "INFEASIBLE"
    assert any(item.get("date") == date(2027, 6, 8) and item.get("shortage") == 1 for item in result["diagnostics"])


def test_approved_comp_off_blocks_but_pending_comp_off_does_not():
    base = build_problem()
    base["availability"] = [{"availability_id": "AV1", "employee_id": "EMP001", "date": date(2027, 6, 8),
                              "availability_type": "comp_off", "approval_status": "approved"}]
    assert RosterSolver(time_limit_seconds=5).solve(base)["status"] == "INFEASIBLE"
    base["availability"][0]["approval_status"] = "pending"
    assert RosterSolver(time_limit_seconds=5).solve(base)["status"] in {"OPTIMAL", "FEASIBLE"}


def test_cross_brand_workload_is_constrained_together():
    problem = build_problem()
    problem["employees"][0]["daily_capacity"] = 1
    second = {**problem["rules"][0], "rule_id": "WR2", "brand_id": "BR002"}
    problem["rules"].append(second)
    problem["allocations"].append({**problem["allocations"][0], "allocation_id": "AL2", "brand_id": "BR002"})
    result = RosterSolver(time_limit_seconds=5).solve(problem)
    assert result["status"] == "INFEASIBLE"
    assert any("capacity" in item["reason"].lower() for item in result["diagnostics"])


def test_overlapping_shifts_cannot_double_book_an_employee():
    problem = build_problem()
    problem["rules"][0].update({"shift_id": "MORNING", "shift_start": "09:00:00", "shift_end": "13:00:00"})
    problem["rules"].append({**problem["rules"][0], "rule_id": "WR2", "brand_id": "BR002", "shift_id": "MIDDAY",
                             "shift_start": "12:00:00", "shift_end": "16:00:00"})
    problem["allocations"].append({**problem["allocations"][0], "allocation_id": "AL2", "brand_id": "BR002", "process_ids": ["CS"]})
    result = RosterSolver(time_limit_seconds=5).solve(problem)
    assert result["status"] == "INFEASIBLE"


def test_solver_handles_two_resources_for_seven_day_coverage():
    employees = [{"employee_id": f"EMP{i}", "employment_status": "active", "daily_capacity": 1,
                  "weekly_working_days": 6, "weekly_off_policy": {"type": "rotational", "required_off_days": 1, "preferred_days": []}}
                 for i in (1, 2)]
    result = RosterSolver(time_limit_seconds=5).solve(build_problem(operating_days=list(range(7)), employees=employees))
    assert result["status"] in {"OPTIMAL", "FEASIBLE"}
    assert len(result["assignments"]) == 30


def test_fixed_weekly_off_remains_a_hard_constraint():
    employee = {"employee_id": "EMP001", "employment_status": "active", "daily_capacity": 3,
                "weekly_working_days": 6, "weekly_off_policy": {"type": "fixed", "required_off_days": 1, "preferred_days": ["Sunday"]}}
    result = RosterSolver(time_limit_seconds=5).solve(build_problem(operating_days=list(range(7)), employees=[employee]))
    assert result["status"] == "INFEASIBLE"
