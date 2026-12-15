from app.api.crud import build_crud_router
from app.schemas.pod import PodCreate

router = build_crud_router("pods", "pods", "pod_id", PodCreate)
