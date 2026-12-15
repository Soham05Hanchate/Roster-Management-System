from app.repositories.base_repository import BaseRepository


class EmployeeRepository(BaseRepository):
    collection_name, id_field = "employees", "employee_id"
