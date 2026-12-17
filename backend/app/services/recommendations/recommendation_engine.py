"""Candidate pipeline. CP-SAT remains the authority for joint feasibility."""

from collections import defaultdict

from app.services.recommendations.candidate_retrieval import retrieve_candidates
from app.services.recommendations.eligibility_filter import filter_candidates
from app.services.recommendations.candidate_scoring import score_candidates
from app.services.roster.input_builder import as_date


def recommend(repositories: dict[str, object], brand_id: str, process_id: str, day,
              required_units: int = 1, affected_pod_id: str | None = None,
              monthly_workloads: dict[str, int] | None = None,
              exclude_employee_id: str | None = None, shift_id: str | None = None) -> dict:
    raw = retrieve_candidates(repositories, brand_id, process_id, day, shift_id)
    eligible, excluded = filter_candidates(repositories, raw, day, required_units, exclude_employee_id, brand_id, process_id)
    raw_employee_ids = {item["employee"]["employee_id"] for item in raw}
    for employee in repositories["employees"].list():
        employee_id = employee["employee_id"]
        if employee_id in raw_employee_ids or employee_id in excluded:
            continue
        if employee.get("employment_status") != "active":
            excluded[employee_id] = "Employee is inactive."
            continue
        allocations = [x for x in repositories["allocations"].list() if x.get("employee_id") == employee_id
                       and x.get("brand_id") == brand_id and process_id in x.get("process_ids", [])]
        if not allocations:
            excluded[employee_id] = "No resource allocation authorizes this employee for the affected brand and process."
        elif not any(x.get("status") == "active" and x.get("approved", True)
                     and as_date(x.get("effective_from")) <= day
                     and (not as_date(x.get("effective_to")) or day <= as_date(x.get("effective_to"))) for x in allocations):
            excluded[employee_id] = "Allocation is pending approval, inactive, or outside its effective dates."
        elif shift_id and not any(not x.get("compatible_shift_ids") or shift_id in x["compatible_shift_ids"] for x in allocations):
            excluded[employee_id] = f"No allocation permits shift {shift_id}."
    raw_employee_ids = {item["employee"]["employee_id"] for item in raw}
    for employee in repositories["employees"].list():
        employee_id = employee["employee_id"]
        if employee_id in raw_employee_ids or employee_id in excluded:
            continue
        if employee.get("employment_status") != "active":
            excluded[employee_id] = "Employee is inactive."
            continue
        allocations = [x for x in repositories["allocations"].list() if x.get("employee_id") == employee_id
                       and x.get("brand_id") == brand_id and process_id in x.get("process_ids", [])]
        if not allocations:
            excluded[employee_id] = "No resource allocation authorizes this employee for the affected brand and process."
        elif not any(x.get("status") == "active" and x.get("approved", True)
                     and (not x.get("effective_to") or x.get("effective_to") >= day) for x in allocations):
            excluded[employee_id] = "Allocation is pending approval, inactive, or outside its effective dates."
    monthly_workloads = monthly_workloads or {}
    max_monthly = max(monthly_workloads.values(), default=1)
    for candidate in eligible:
        candidate["monthly_workload"] = monthly_workloads.get(candidate["employee"]["employee_id"], 0)
        candidate["max_monthly_workload"] = max_monthly
    scored = score_candidates(eligible, affected_pod_id)
    return {"candidates": scored, "excluded_candidates": excluded,
            "verification": "Candidates are individually eligible; proposed combinations require roster CP-SAT re-optimization."}
