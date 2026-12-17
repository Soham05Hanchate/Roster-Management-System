"""Expand effective operating rules into per-day coverage requirements."""

from app.services.roster.input_builder import as_date


def build_demand(problem: dict) -> dict[tuple[str, str, object], dict]:
    demand = {}
    holidays_by_date = {}
    for holiday in problem["holidays"]:
        holidays_by_date.setdefault(as_date(holiday["date"]), []).append(holiday)
    for rule in problem["rules"]:
        effective_from = as_date(rule["effective_from"])
        effective_to = as_date(rule.get("effective_to"))
        overrides = {as_date(x["date"]): x for x in rule.get("special_date_overrides", [])}
        for day in problem["dates"]:
            if day < effective_from or (effective_to and day > effective_to):
                continue
            operating = day.weekday() in rule.get("operating_days", range(7))
            has_applicable_holiday = any(not x.get("applicable_brand_ids") or rule["brand_id"] in x["applicable_brand_ids"] for x in holidays_by_date.get(day, []))
            if has_applicable_holiday and not rule.get("works_on_public_holidays", False):
                operating = False
            override = overrides.get(day, {})
            if override.get("operating") is not None:
                operating = override["operating"]
            if not operating:
                continue
            minimum = override.get("minimum_staffing", rule.get("minimum_staffing", 0))
            maximum = override.get("maximum_staffing", rule.get("maximum_staffing"))
            demand[(rule["brand_id"], rule["process_id"], day)] = {
                "minimum": minimum, "maximum": maximum,
                "workload": rule.get("workload_per_assignment", 1), "rule_id": rule["rule_id"],
                "shift_id": rule.get("shift_id"), "shift_start": rule.get("shift_start"), "shift_end": rule.get("shift_end"),
            }
    return demand
