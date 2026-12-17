"""Independent minimum and maximum coverage checks."""

from collections import Counter

from app.services.roster.input_builder import as_date

from app.services.roster.demand_builder import build_demand


def validate_coverage(problem: dict, entries: list[dict]) -> list[dict]:
    demand = build_demand(problem)
    counts = Counter()
    for entry in entries:
        for assignment in entry.get("assignments", []):
            counts[(assignment["brand_id"], assignment["process_id"], as_date(entry["date"]))] += 1
    findings = []
    for (brand_id, process_id, day), rule in demand.items():
        actual = counts[(brand_id, process_id, day)]
        if actual < rule["minimum"]:
            findings.append({"conflict_type": "coverage_shortage", "severity": "Critical", "date": day,
                             "brand_id": brand_id, "process_id": process_id, "required_staffing": rule["minimum"],
                             "available_staffing": actual, "shortage": rule["minimum"] - actual,
                             "explanation": f"{brand_id}/{process_id} requires {rule['minimum']} staff; {actual} assigned."})
        if rule["maximum"] is not None and actual > rule["maximum"]:
            findings.append({"conflict_type": "coverage_excess", "severity": "Critical", "date": day,
                             "brand_id": brand_id, "process_id": process_id, "required_staffing": rule["maximum"],
                             "available_staffing": actual, "shortage": 0,
                             "explanation": f"{brand_id}/{process_id} allows at most {rule['maximum']} staff; {actual} assigned."})
    return findings
