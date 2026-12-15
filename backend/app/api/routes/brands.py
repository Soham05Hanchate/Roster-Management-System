from app.api.crud import build_crud_router
from app.schemas.brand import BrandCreate

router = build_crud_router("brands", "brands", "brand_id", BrandCreate)
