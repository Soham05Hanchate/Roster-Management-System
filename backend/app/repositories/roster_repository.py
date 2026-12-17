from datetime import datetime, timezone

from app.repositories.base_repository import BaseRepository
from app.utils.date_utils import to_mongo_compatible


class RosterRepository(BaseRepository):
    collection_name, id_field = "rosters", "roster_id"


class RosterEntryRepository(BaseRepository):
    collection_name, id_field = "roster_entries", "roster_entry_id"

    def create_many(self, documents: list[dict]) -> list[dict]:
        if not documents:
            return []
        now = datetime.now(timezone.utc)
        records = [to_mongo_compatible(dict(document)) for document in documents]
        for record in records:
            record.setdefault("created_at", now)
            record.setdefault("updated_at", record["created_at"])
        self.collection.insert_many(records, ordered=True)
        return records

    def list_for_roster(self, roster_id: str) -> list[dict]:
        return self.list({"roster_id": roster_id})

    def delete_for_roster(self, roster_id: str) -> None:
        self.collection.delete_many({"roster_id": roster_id})
