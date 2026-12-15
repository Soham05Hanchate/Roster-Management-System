"""Create unique business-key indexes for all Phase 1 collections."""

from pymongo.database import Database

from app.core.constants import BUSINESS_ID_FIELDS, ENTITY_COLLECTIONS


def ensure_indexes(database: Database) -> None:
    for route_name, collection in ENTITY_COLLECTIONS.items():
        database[collection].create_index(BUSINESS_ID_FIELDS[route_name], unique=True)
    database["employee_availability"].create_index([("employee_id", 1), ("date", 1), ("availability_type", 1)])
    database["resource_allocations"].create_index([("employee_id", 1), ("brand_id", 1), ("effective_from", 1)])
