from app.repositories.base_repository import BaseRepository


class RosterRepository(BaseRepository):
    collection_name, id_field = "rosters", "roster_id"


class RosterEntryRepository(BaseRepository):
    collection_name, id_field = "roster_entries", "roster_entry_id"
