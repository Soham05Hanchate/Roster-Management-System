"""Shared domain constants used by foundation services."""

ENTITY_COLLECTIONS = {
    "employees": "employees",
    "brands": "brands",
    "processes": "processes",
    "pods": "pods",
    "allocations": "resource_allocations",
    "working-rules": "brand_process_rules",
    "availability": "employee_availability",
    "holidays": "public_holidays",
    "rosters": "rosters",
    "roster-entries": "roster_entries",
    "conflicts": "conflicts",
}

BUSINESS_ID_FIELDS = {
    "employees": "employee_id", "brands": "brand_id", "processes": "process_id",
    "pods": "pod_id", "allocations": "allocation_id", "working-rules": "rule_id",
    "availability": "availability_id", "holidays": "holiday_id", "rosters": "roster_id",
    "roster-entries": "roster_entry_id",
    "conflicts": "conflict_id",
}
