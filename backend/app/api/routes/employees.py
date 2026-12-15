from app.api.crud import build_crud_router
from app.schemas.employee import EmployeeCreate

router = build_crud_router("employees", "employees", "employee_id", EmployeeCreate)
