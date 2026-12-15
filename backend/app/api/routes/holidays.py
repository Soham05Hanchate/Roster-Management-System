from app.api.crud import build_crud_router
from app.schemas.holiday import HolidayCreate

router = build_crud_router("holidays", "holidays", "holiday_id", HolidayCreate)
