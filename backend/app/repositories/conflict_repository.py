from app.repositories.base_repository import BaseRepository


class ConflictRepository(BaseRepository):
    collection_name, id_field = "conflicts", "conflict_id"
