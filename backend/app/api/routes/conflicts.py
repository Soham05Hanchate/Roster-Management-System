from app.api.crud import build_crud_router
from app.schemas.conflict import ConflictRead

router = build_crud_router("conflicts", "conflicts", "conflict_id", ConflictRead)
