from app.repositories.base_repository import BaseRepository


class AvailabilityRepository(BaseRepository):
    collection_name, id_field = "employee_availability", "availability_id"
