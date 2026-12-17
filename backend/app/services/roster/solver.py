"""CP-SAT roster model with best-effort coverage and hard eligibility/capacity rules."""

from collections import defaultdict

from ortools.sat.python import cp_model

from app.services.roster.demand_builder import build_demand
from app.services.roster.input_builder import as_date

DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
BLOCKING_TYPES = {"approved_leave", "comp_off", "unavailable", "weekly_off"}


def is_blocked(record: dict) -> bool:
    kind = record.get("availability_type")
    if kind == "approved_leave":
        return record.get("approval_status") != "rejected"
    if kind == "comp_off":
        return record.get("approval_status") in {"approved", "not_required"}
    return kind in {"unavailable", "weekly_off"} or (kind == "planned_leave" and record.get("approval_status") == "approved")


class RosterSolver:
    def __init__(self, time_limit_seconds: int = 20):
        self.time_limit_seconds = time_limit_seconds

    def solve(self, problem: dict, frozen_assignments: list[dict] | None = None,
              frozen_work: dict[tuple[str, object], bool] | None = None) -> dict:
        demand = build_demand(problem)
        model = cp_model.CpModel()
        employees = {e["employee_id"]: e for e in problem["employees"]}
        eligibility = defaultdict(list)
        for allocation in problem["allocations"]:
            start, end = as_date(allocation["effective_from"]), as_date(allocation.get("effective_to"))
            for (brand_id, process_id, day) in demand:
                shift_id = demand[(brand_id, process_id, day)].get("shift_id")
                compatible_shifts = allocation.get("compatible_shift_ids", [])
                if (allocation["brand_id"] == brand_id and process_id in allocation["process_ids"]
                        and (not compatible_shifts or shift_id in compatible_shifts)
                        and start <= day and (end is None or day <= end)):
                    eligibility[(allocation["employee_id"], brand_id, process_id, day)].append(allocation)

        blocked = {(record["employee_id"], as_date(record["date"])) for record in problem["availability"] if is_blocked(record)}
        x = {}
        workloads = {}
        shift_windows = {}
        by_day_employee = defaultdict(list)
        for employee_id in employees:
            for (brand_id, process_id, day), required in demand.items():
                allocs = eligibility.get((employee_id, brand_id, process_id, day), [])
                if not allocs or (employee_id, day) in blocked:
                    continue
                key = (employee_id, brand_id, process_id, day)
                x[key] = model.NewBoolVar(f"x_{employee_id}_{brand_id}_{process_id}_{day.day}")
                workloads[key] = required["workload"]
                shift_windows[key] = (required.get("shift_id"), required.get("shift_start"), required.get("shift_end"))
                by_day_employee[(employee_id, day)].append(x[key])
        w = {(employee_id, day): model.NewBoolVar(f"w_{employee_id}_{day.day}") for employee_id in employees for day in problem["dates"]}

        for key, variable in x.items():
            model.Add(variable <= w[(key[0], key[3])])
        for employee_id in employees:
            for day in problem["dates"]:
                candidates = [key for key in x if key[0] == employee_id and key[3] == day]
                for index, first in enumerate(candidates):
                    first_start, first_end = shift_windows[first][1:]
                    if first_start is None:
                        continue
                    for second in candidates[index + 1:]:
                        second_start, second_end = shift_windows[second][1:]
                        if second_start is not None and first_start < second_end and second_start < first_end:
                            model.Add(x[first] + x[second] <= 1)
        for item in frozen_assignments or []:
            key = (item["employee_id"], item["brand_id"], item["process_id"], as_date(item["date"]))
            if key in x:
                model.Add(x[key] == 1)
            else:
                model.Add(0 == 1)
        for key, working in (frozen_work or {}).items():
            if key in w:
                model.Add(w[key] == int(working))
        for (employee_id, day), work_var in w.items():
            assignments = by_day_employee[(employee_id, day)]
            if assignments:
                model.Add(sum(assignments) >= work_var)
                model.Add(sum(assignments) <= len(assignments) * work_var)
            else:
                model.Add(work_var == 0)
            if (employee_id, day) in blocked:
                model.Add(work_var == 0)
            model.Add(sum(workloads[k] * x[k] for k in x if k[0] == employee_id and k[3] == day) <= employees[employee_id].get("daily_capacity", 1))

        shortage_vars = []
        for (brand_id, process_id, day), requirement in demand.items():
            matching = [variable for (employee_id, b, p, d), variable in x.items() if b == brand_id and p == process_id and d == day]
            shortage = model.NewIntVar(0, requirement["minimum"], f"shortage_{brand_id}_{process_id}_{day.day}")
            shortage_vars.append(shortage)
            model.Add(sum(matching) + shortage >= requirement["minimum"])
            if requirement["maximum"] is not None:
                model.Add(sum(matching) <= requirement["maximum"])

        # A resource allocation's capacity is shared across all of that employee's processes for the brand/day.
        for allocation in problem["allocations"]:
            allocation_start, allocation_end = as_date(allocation["effective_from"]), as_date(allocation.get("effective_to"))
            for day in problem["dates"]:
                if not allocation_start <= day or (allocation_end and day > allocation_end):
                    continue
                assigned = [x[(allocation["employee_id"], allocation["brand_id"], pid, day)] * workloads[(allocation["employee_id"], allocation["brand_id"], pid, day)]
                            for pid in allocation["process_ids"] if (allocation["employee_id"], allocation["brand_id"], pid, day) in x]
                if assigned:
                    model.Add(sum(assigned) <= allocation.get("daily_capacity", employees[allocation["employee_id"]].get("daily_capacity", 1)))

        # Bound each employee's working days by the configured policy in calendar-week segments.
        weeks = defaultdict(list)
        for day in problem["dates"]:
            iso = day.isocalendar()
            weeks[(iso.year, iso.week)].append(day)
        for employee_id, employee in employees.items():
            policy = employee.get("weekly_off_policy", {})
            required_off = policy.get("required_off_days", 1)
            fixed_days = {name.lower() for name in policy.get("preferred_days", [])} if policy.get("type") == "fixed" else set()
            for days in weeks.values():
                # Off-days for an incomplete month-edge week may fall outside this roster's date range.
                off_count = required_off if len(days) == 7 else 0
                weekly_capacity = min(len(days), employee.get("weekly_working_days", 6))
                max_days = min(len(days) - off_count, weekly_capacity)
                if max_days >= 0:
                    model.Add(sum(w[(employee_id, day)] for day in days) <= max_days)
                for day in days:
                    if DAY_NAMES[day.weekday()].lower() in fixed_days:
                        model.Add(w[(employee_id, day)] == 0)

        # Soft preferences and fairness are optimized without relaxing any hard rule.
        preference_penalties = []
        for employee_id, employee in employees.items():
            preferred = {name.lower() for name in employee.get("weekly_off_policy", {}).get("preferred_days", [])}
            if employee.get("weekly_off_policy", {}).get("type") != "fixed":
                preference_penalties.extend(5 * w[(employee_id, day)] for day in problem["dates"] if DAY_NAMES[day.weekday()].lower() in preferred)
        load_vars = []
        for employee_id in employees:
            load = model.NewIntVar(0, 10000, f"monthly_load_{employee_id}")
            model.Add(load == sum(workloads[key] * variable for key, variable in x.items() if key[0] == employee_id))
            load_vars.append(load)
        load_min = model.NewIntVar(0, 10000, "minimum_monthly_load")
        load_max = model.NewIntVar(0, 10000, "maximum_monthly_load")
        if load_vars:
            model.AddMinEquality(load_min, load_vars)
            model.AddMaxEquality(load_max, load_vars)
        consecutive_penalties = []
        for employee_id in employees:
            for offset in range(max(0, len(problem["dates"]) - 5)):
                window = problem["dates"][offset:offset + 6]
                indicator = model.NewBoolVar(f"consecutive_{employee_id}_{offset}")
                model.Add(sum(w[(employee_id, day)] for day in window) <= 5 + indicator)
                consecutive_penalties.append(2 * indicator)
        soft_cost_bound = (20 * 10000 + 5 * len(employees) * len(problem["dates"])
                           + 2 * len(employees) * max(0, len(problem["dates"]) - 5))
        shortage_penalty = soft_cost_bound + 1
        model.Minimize(shortage_penalty * sum(shortage_vars) + 20 * (load_max - load_min)
                       + sum(preference_penalties) + sum(consecutive_penalties))

        solver = cp_model.CpSolver()
        solver.parameters.max_time_in_seconds = self.time_limit_seconds
        solver.parameters.num_search_workers = 8
        status = solver.Solve(model)
        status_name = solver.StatusName(status)
        if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
            return {"status": status_name, "assignments": [], "diagnostics": self._shortages(problem, demand, eligibility, blocked)}

        assignments = []
        for (employee_id, brand_id, process_id, day), variable in x.items():
            if solver.Value(variable):
                assignments.append({"employee_id": employee_id, "brand_id": brand_id, "process_id": process_id,
                                    "date": day, "workload_units": workloads[(employee_id, brand_id, process_id, day)],
                                    "shift_id": shift_windows[(employee_id, brand_id, process_id, day)][0]})
        diagnostics = []
        assigned_counts = defaultdict(int)
        for assignment in assignments:
            assigned_counts[(assignment["brand_id"], assignment["process_id"], assignment["date"])] += 1
        for (brand_id, process_id, day), requirement in demand.items():
            shortage = max(0, requirement["minimum"] - assigned_counts[(brand_id, process_id, day)])
            if shortage:
                diagnostics.append({"brand_id": brand_id, "process_id": process_id, "date": day,
                                    "required_staffing": requirement["minimum"],
                                    "available_staffing": assigned_counts[(brand_id, process_id, day)],
                                    "shortage": shortage,
                                    "reason": "Best-effort roster leaves coverage unfilled to preserve employee eligibility, availability, capacity, and weekly work limits."})
        return {"status": "INFEASIBLE" if diagnostics else status_name,
                "assignments": assignments, "diagnostics": diagnostics}

    @staticmethod
    def _shortages(problem, demand, eligibility, blocked):
        shortages = []
        for (brand_id, process_id, day), requirement in demand.items():
            candidates = {employee_id for employee_id, b, p, d in eligibility if b == brand_id and p == process_id and d == day and (employee_id, day) not in blocked}
            shortage = max(0, requirement["minimum"] - len(candidates))
            if shortage:
                shortages.append({"brand_id": brand_id, "process_id": process_id, "date": day,
                                  "required_staffing": requirement["minimum"], "available_staffing": len(candidates),
                                  "shortage": shortage, "reason": "Eligible, available employees are below minimum coverage."})
        if not shortages:
            shortages.append({"reason": "No solution satisfies coverage, workload capacity, and weekly-off rules together. Review capacity and weekly-off constraints."})
        return shortages
