"""FastAPI dependencies for database-backed services."""

from fastapi import Depends

from app.database.connection import ensure_default_database_indexes, get_database
from app.repositories.allocation_repository import AllocationRepository
from app.repositories.availability_repository import AvailabilityRepository
from app.repositories.brand_repository import BrandRepository
from app.repositories.conflict_repository import ConflictRepository
from app.repositories.employee_repository import EmployeeRepository
from app.repositories.holiday_repository import HolidayRepository
from app.repositories.pod_repository import PodRepository
from app.repositories.process_repository import ProcessRepository
from app.repositories.roster_repository import RosterEntryRepository, RosterRepository
from app.repositories.rule_repository import RuleRepository
from app.services.data_management import DataManagementService
from app.services.roster.roster_manager import RosterManager
from app.services.conflicts.conflict_manager import ConflictManager


REPOSITORY_TYPES = {
    "employees": EmployeeRepository, "brands": BrandRepository, "processes": ProcessRepository,
    "pods": PodRepository, "allocations": AllocationRepository, "working-rules": RuleRepository,
    "availability": AvailabilityRepository, "holidays": HolidayRepository,
    "rosters": RosterRepository, "roster-entries": RosterEntryRepository, "conflicts": ConflictRepository,
}


def get_repositories(database=None):
    if database is None:
        ensure_default_database_indexes()
        database = get_database()
    return {name: repo_type(database) for name, repo_type in REPOSITORY_TYPES.items()}


def get_data_service(repositories=Depends(get_repositories)) -> DataManagementService:
    return DataManagementService(repositories)


def get_dashboard_service(repositories=Depends(get_repositories)):
    from app.services.dashboard.dashboard_service import DashboardService

    return DashboardService(repositories)


def get_roster_manager(repositories=Depends(get_repositories)):
    from app.core.config import get_settings

    return RosterManager(repositories, get_settings().solver_time_limit_seconds)


def get_conflict_manager(repositories=Depends(get_repositories), roster_manager=Depends(get_roster_manager)):
    return ConflictManager(repositories, roster_manager)
