"""Retrieve active employees with allocations for a requested responsibility."""

from app.services.roster.input_builder import as_date


def retrieve_candidates(repositories: dict[str, object], brand_id: str, process_id: str, day, shift_id: str | None = None):
    employees = {x["employee_id"]: x for x in repositories["employees"].list() if x.get("employment_status") == "active"}
    candidates = []
    for allocation in repositories["allocations"].list():
        start, end = as_date(allocation["effective_from"]), as_date(allocation.get("effective_to"))
        if (allocation.get("status") == "active" and allocation.get("approved", True)
                and allocation.get("brand_id") == brand_id and process_id in allocation.get("process_ids", [])
                and (not allocation.get("compatible_shift_ids") or shift_id in allocation["compatible_shift_ids"])
                and start <= day and (end is None or day <= end) and allocation["employee_id"] in employees):
            candidates.append({"employee": employees[allocation["employee_id"]], "allocation": allocation})
    return candidates
