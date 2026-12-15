from app.api.crud import build_crud_router
from app.schemas.process import ProcessCreate

router = build_crud_router("processes", "processes", "process_id", ProcessCreate)
