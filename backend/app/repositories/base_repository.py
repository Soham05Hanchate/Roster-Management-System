"""Shared Mongo CRUD primitives; concrete repositories declare their collection/key."""

from datetime import datetime, timezone
from typing import Any

from pymongo.collection import Collection
from pymongo.errors import DuplicateKeyError

from app.core.exceptions import ConcurrentUpdateError, DuplicateEntityError, NotFoundError
from app.utils.date_utils import to_mongo_compatible


class BaseRepository:
    collection_name: str
    id_field: str

    def __init__(self, database):
        self.collection: Collection = database[self.collection_name]

    def list(self, filters: dict[str, Any] | None = None) -> list[dict]:
        return list(self.collection.find(filters or {}, {"_id": 0}).sort(self.id_field, 1))

    def get(self, business_id: str) -> dict:
        result = self.collection.find_one({self.id_field: business_id}, {"_id": 0})
        if result is None:
            raise NotFoundError(f"{self.collection_name} record '{business_id}' was not found")
        return result

    def create(self, document: dict) -> dict:
        document = to_mongo_compatible(dict(document))
        document.setdefault("created_at", datetime.now(timezone.utc))
        document.setdefault("updated_at", document["created_at"])
        if self.collection.find_one({self.id_field: document[self.id_field]}, {"_id": 1}):
            raise DuplicateEntityError(f"{self.id_field} '{document[self.id_field]}' already exists")
        try:
            self.collection.insert_one(document)
        except DuplicateKeyError as exc:
            raise DuplicateEntityError(f"{self.id_field} '{document[self.id_field]}' already exists") from exc
        return self.get(document[self.id_field])

    def update(self, business_id: str, changes: dict, expected_updated_at=None) -> dict:
        self.get(business_id)
        changes = to_mongo_compatible(dict(changes))
        changes.pop(self.id_field, None)
        changes.pop("created_at", None)
        changes["updated_at"] = datetime.now(timezone.utc)
        query = {self.id_field: business_id}
        if expected_updated_at is not None:
            query["updated_at"] = expected_updated_at
        result = self.collection.update_one(query, {"$set": changes})
        if expected_updated_at is not None and not result.matched_count:
            raise ConcurrentUpdateError(f"{self.id_field} '{business_id}' changed since it was loaded; reload before editing")
        return self.get(business_id)

    def delete(self, business_id: str) -> None:
        result = self.collection.delete_one({self.id_field: business_id})
        if not result.deleted_count:
            raise NotFoundError(f"{self.collection_name} record '{business_id}' was not found")
