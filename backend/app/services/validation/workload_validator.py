"""Independent daily workload and cross-brand capacity checks."""

from collections import defaultdict

def validate_workload(problem: dict, entries: list[dict]) -> list[dict]:
    employees = {x["employee_id"]: x for x in problem["employees"]}
    rules = {(x["brand_id"], x["process_id"]): x for x in problem["rules"]}
    findings = []
    for entry in entries:
        employee_id = entry["employee_id"]
        day = entry["date"]
        total = 0
        assigned_by_process = defaultdict(int)
        for item in entry.get("assignments", []):
            rule = rules.get((item["brand_id"], item["process_id"]))
            units = item.get("workload_units", rule.get("workload_per_assignment", 1) if rule else 1)
            total += units
            assigned_by_process[(item["brand_id"], item["process_id"])] += units
        if entry.get("workload", total) != total:
            findings.append({"conflict_type": "workload_total_mismatch", "severity": "Critical", "date": day,
                             "employee_id": employee_id, "explanation": f"Stored workload {entry.get('workload')} does not equal assignment workload {total}."})
        capacity = employees.get(employee_id, {}).get("daily_capacity", 0)
        if total > capacity:
            findings.append({"conflict_type": "daily_workload_exceeded", "severity": "Critical", "date": day,
                             "employee_id": employee_id, "explanation": f"Daily workload {total} exceeds capacity {capacity} across brands."})
        for allocation in problem["allocations"]:
            if allocation["employee_id"] != employee_id:
                continue
            brand_id = allocation["brand_id"]
            units = sum(assigned_by_process[(brand_id, process_id)] for process_id in allocation.get("process_ids", []))
            limit = allocation.get("daily_capacity", capacity)
            if units > limit:
                findings.append({"conflict_type": "allocation_capacity_exceeded", "severity": "Critical", "date": day,
                                 "employee_id": employee_id, "brand_id": brand_id,
                                 "explanation": f"Brand workload {units} exceeds allocation capacity {limit}."})
    return findings
