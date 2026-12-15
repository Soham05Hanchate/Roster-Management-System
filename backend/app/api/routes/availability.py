from app.api.crud import build_crud_router
from app.schemas.availability import AvailabilityCreate

router = build_crud_router("availability", "availability", "availability_id", AvailabilityCreate)
