"""Independent operating-calendar, duplicate and weekly-off checks."""

from collections import defaultdict
from math import ceil

from app.services.roster.demand_builder import build_demand
from app.services.roster.input_builder import as_date


def validate_rules(problem: dict, entries: list[dict]) -> list[dict]:
    demand = build_demand(problem)
    findings = []
    rules = {(x["brand_id"], x["process_id"]): x for x in problem["rules"]}
    employee_days = defaultdict(list)
    for entry in entries:
        day = as_date(entry["date"])
        employee_days[entry["employee_id"]].append((day, entry))
        if bool(entry.get("assignments")) != (entry.get("working_status") == "working"):
            findings.append({"conflict_type": "working_status_mismatch", "severity": "Critical", "date": day,
                             "employee_id": entry["employee_id"],
                             "explanation": "Employee working status must be 'working' exactly when one or more assignments exist."})
        seen = set()
        for assignment in entry.get("assignments", []):
            key = (assignment["brand_id"], assignment["process_id"])
            rule = rules.get(key)
            if rule and rule.get("shift_id") and assignment.get("shift_id") != rule["shift_id"]:
                findings.append({"conflict_type": "shift_mismatch", "severity": "Critical", "date": day,
                                 "employee_id": entry["employee_id"], "brand_id": key[0], "process_id": key[1],
                                 "explanation": f"Assignment shift {assignment.get('shift_id')} does not match required shift {rule['shift_id']}."})
            if key in seen:
                findings.append({"conflict_type": "duplicate_assignment", "severity": "Critical", "date": day,
                                 "employee_id": entry["employee_id"], "brand_id": key[0], "process_id": key[1],
                                 "explanation": "Employee has duplicate assignment rows for the same process and date."})
            seen.add(key)
            if (key[0], key[1], day) not in demand:
                findings.append({"conflict_type": "closed_calendar_assignment", "severity": "Critical", "date": day,
                                 "employee_id": entry["employee_id"], "brand_id": key[0], "process_id": key[1],
                                 "explanation": "Assignment falls outside the configured operating calendar."})
        assigned = entry.get("assignments", [])
        for i, first in enumerate(assigned):
            first_rule = rules.get((first["brand_id"], first["process_id"]), {})
            first_start, first_end = first_rule.get("shift_start"), first_rule.get("shift_end")
            for second in assigned[i + 1:]:
                second_rule = rules.get((second["brand_id"], second["process_id"]), {})
                second_start, second_end = second_rule.get("shift_start"), second_rule.get("shift_end")
                if first_start and first_end and second_start and second_end and first_start < second_end and second_start < first_end:
                    findings.append({"conflict_type": "shift_overlap", "severity": "Critical", "date": day,
                                     "employee_id": entry["employee_id"], "explanation": "Employee is assigned to overlapping shifts on the same date."})
    for employee in problem["employees"]:
        weeks = defaultdict(list)
        for day, entry in employee_days[employee["employee_id"]]:
            iso = day.isocalendar()
            weeks[(iso.year, iso.week)].append((day, entry))
        policy = employee.get("weekly_off_policy", {})
        for days in weeks.values():
            work_count = sum(bool(entry.get("assignments")) for _, entry in days)
            if len(days) == 7:
                max_days = min(employee.get("weekly_working_days", 6), 7 - policy.get("required_off_days", 1))
            else:
                max_days = ceil(employee.get("weekly_working_days", 6) * len(days) / 7)
            if work_count > max_days:
                findings.append({"conflict_type": "weekly_off_violation", "severity": "Critical", "employee_id": employee["employee_id"],
                                 "date": days[-1][0], "explanation": f"Employee works {work_count} days in a {len(days)}-day month segment; maximum is {max_days}."})
            if policy.get("type") == "fixed":
                preferred = {str(x).lower() for x in policy.get("preferred_days", [])}
                for day, entry in days:
                    if day.strftime("%A").lower() in preferred and entry.get("assignments"):
                        findings.append({"conflict_type": "fixed_weekly_off_violation", "severity": "Critical", "date": day,
                                         "employee_id": employee["employee_id"], "explanation": "Employee is scheduled on a configured fixed weekly off."})
    return findings
