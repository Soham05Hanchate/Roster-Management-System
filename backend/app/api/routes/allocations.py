from app.api.crud import build_crud_router
from app.schemas.allocation import AllocationCreate

router = build_crud_router("allocations", "allocations", "allocation_id", AllocationCreate)
