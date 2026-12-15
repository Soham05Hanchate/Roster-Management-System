from app.repositories.base_repository import BaseRepository


class ProcessRepository(BaseRepository):
    collection_name, id_field = "processes", "process_id"
