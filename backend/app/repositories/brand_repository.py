from app.repositories.base_repository import BaseRepository


class BrandRepository(BaseRepository):
    collection_name, id_field = "brands", "brand_id"
