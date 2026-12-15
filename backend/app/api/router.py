from fastapi import APIRouter

from app.api.routes import allocations, availability, brands, conflicts, dashboard, employees, health, holidays, pods, processes, rosters, working_rules

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(dashboard.router)
for entity_router in (
    employees.router, brands.router, processes.router, pods.router, allocations.router,
    working_rules.router, availability.router, holidays.router, rosters.router,
    rosters.entries_router, conflicts.router,
):
    api_router.include_router(entity_router)
