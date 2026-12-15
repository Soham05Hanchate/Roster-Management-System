from app.repositories.base_repository import BaseRepository


class AllocationRepository(BaseRepository):
    collection_name, id_field = "resource_allocations", "allocation_id"
