"""Run independent validation rules and return structured findings."""

from app.services.validation.availability_validator import validate_availability
from app.services.validation.coverage_validator import validate_coverage
from app.services.validation.rule_validator import validate_rules
from app.services.validation.workload_validator import validate_workload


def validate_roster(problem: dict, entries: list[dict]) -> list[dict]:
    return (validate_coverage(problem, entries) + validate_availability(problem, entries)
            + validate_workload(problem, entries) + validate_rules(problem, entries))
