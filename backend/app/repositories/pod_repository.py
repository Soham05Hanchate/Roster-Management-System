from app.repositories.base_repository import BaseRepository


class PodRepository(BaseRepository):
    collection_name, id_field = "pods", "pod_id"
