from app.core.constants import ENTITY_COLLECTIONS
from scripts import seed_database


class FakeCollection:
    def __init__(self):
        self.documents = {}

    def create_index(self, *args, **kwargs):
        return "mock-index"

    def replace_one(self, query, document, upsert=False):
        self.documents[query[next(iter(query))]] = document


class FakeDatabase:
    def __init__(self):
        self.collections = {}

    def __getitem__(self, name):
        return self.collections.setdefault(name, FakeCollection())


def test_seed_creates_expected_relationships_and_is_idempotent(monkeypatch):
    fake_db = FakeDatabase()
    monkeypatch.setattr(seed_database, "get_database", lambda: fake_db)
    seed_database.seed_database()
    first_counts = {name: len(fake_db[name].documents) for name in ENTITY_COLLECTIONS.values()}
    seed_database.seed_database()
    second_counts = {name: len(fake_db[name].documents) for name in ENTITY_COLLECTIONS.values()}

    assert first_counts["employees"] == 30
    assert first_counts["brands"] == 10
    assert first_counts["pods"] == 4
    assert first_counts["processes"] == 5
    assert first_counts["brand_process_rules"] == 50
    assert second_counts == first_counts

    allocations = list(fake_db["resource_allocations"].documents.values())
    assert {item["employee_id"] for item in allocations if item["brand_id"] == "BR009"} == {f"EMP{i:03d}" for i in range(21, 26)}
    assert {item["employee_id"] for item in allocations if item["brand_id"] == "BR010"} == {f"EMP{i:03d}" for i in range(21, 31)}
    assert sum(item["brand_id"] == "BR010" for item in allocations) == 10
    for brand_number in range(1, 9):
        brand_id = f"BR{brand_number:03d}"
        assert sum(item["brand_id"] == brand_id for item in allocations) == 1
    availability = list(fake_db["employee_availability"].documents.values())
    assert any(item["availability_type"] == "approved_leave" for item in availability)
    assert any(item["availability_type"] == "comp_off" for item in fake_db["employee_availability"].documents.values())
    assert len({tuple(item["operating_days"]) for item in fake_db["brand_process_rules"].documents.values()}) > 1
    assert any(item["employee_id"] == "EMP001" and item["date"].date().isoformat() == "2027-01-12" and item["availability_type"] == "approved_leave" for item in availability)
