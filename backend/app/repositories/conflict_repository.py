from app.repositories.base_repository import BaseRepository


class ConflictRepository(BaseRepository):
    collection_name, id_field = "conflicts", "conflict_id"

    def delete_for_roster(self, roster_id: str) -> None:
        self.collection.delete_many({"roster_id": roster_id})

    def replace_for_roster(self, roster_id: str, findings: list[dict]) -> list[dict]:
        self.collection.delete_many({"roster_id": roster_id})
        saved = []
        for finding in findings:
            from app.utils.id_generator import new_business_id
            record = {**finding, "conflict_id": new_business_id("CF"), "roster_id": roster_id, "status": "Open"}
            saved.append(self.create(record))
        return saved
