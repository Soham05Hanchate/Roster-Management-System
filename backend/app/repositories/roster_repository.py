from app.repositories.base_repository import BaseRepository


class RosterRepository(BaseRepository):
    collection_name, id_field = "rosters", "roster_id"


class RosterEntryRepository(BaseRepository):
    collection_name, id_field = "roster_entries", "roster_entry_id"

    def list_for_roster(self, roster_id: str) -> list[dict]:
        return self.list({"roster_id": roster_id})

    def delete_for_roster(self, roster_id: str) -> None:
        self.collection.delete_many({"roster_id": roster_id})
