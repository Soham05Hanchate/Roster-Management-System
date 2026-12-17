"""Transparent weighted score for already-eligible replacement employees."""


def score_candidates(candidates: list[dict], affected_pod_id: str | None = None):
    scored = []
    max_capacity = max((x["remaining_capacity"] for x in candidates), default=1)
    for item in candidates:
        employee, allocation = item["employee"], item["allocation"]
        qualification = 30.0
        availability = 20.0
        capacity = 20.0 * item["remaining_capacity"] / max_capacity
        brand_familiarity = 15.0
        pod_familiarity = 10.0 if affected_pod_id and employee.get("pod_id") == affected_pod_id else 5.0
        fairness = 5.0 * (1.0 - item.get("monthly_workload", 0) / max(1, item.get("max_monthly_workload", 1)))
        score = round(qualification + availability + capacity + brand_familiarity + pod_familiarity + fairness, 2)
        scored.append({"employee_id": employee["employee_id"], "name": employee["name"], "pod_id": employee["pod_id"],
                       "allocation_id": allocation["allocation_id"], "remaining_capacity": item["remaining_capacity"],
                       "score": score, "score_breakdown": {"qualification": qualification, "availability": availability,
                       "capacity": round(capacity, 2), "brand_familiarity": brand_familiarity,
                       "pod_familiarity": pod_familiarity, "workload_fairness": round(fairness, 2)},
                       "eligibility_explanation": "Active, allocated, available, and within daily capacity."})
    return sorted(scored, key=lambda x: (-x["score"], x["employee_id"]))
