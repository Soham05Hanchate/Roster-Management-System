from app.core.constants import ENTITY_COLLECTIONS
from app.api.dependencies import get_repositories
from app.services.roster.roster_generator import RosterGenerator
from scripts import seed_database
import mongomock


class FakeCollection:
    def __init__(self):
        self.documents = {}

    def create_index(self, *args, **kwargs):
        return "mock-index"

    def replace_one(self, query, document, upsert=False):
        self.documents[query[next(iter(query))]] = document

    def find_one(self, query, projection=None):
        return self.documents.get(query[next(iter(query))])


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
    first_created_at = fake_db["employees"].documents["EMP001"]["created_at"]
    seed_database.seed_database()
    second_counts = {name: len(fake_db[name].documents) for name in ENTITY_COLLECTIONS.values()}

    assert first_counts["employees"] == 31
    assert first_counts["brands"] == 10
    assert first_counts["pods"] == 4
    assert first_counts["processes"] == 5
    assert first_counts["brand_process_rules"] == 50
    assert second_counts == first_counts
    assert fake_db["employees"].documents["EMP001"]["created_at"] == first_created_at

    allocations = list(fake_db["resource_allocations"].documents.values())
    assert {item["employee_id"] for item in allocations if item["brand_id"] == "BR009"} == {f"EMP{i:03d}" for i in range(21, 26)}
    assert {item["employee_id"] for item in allocations if item["brand_id"] == "BR010"} == {f"EMP{i:03d}" for i in range(21, 32)}
    assert sum(item["brand_id"] == "BR010" for item in allocations) == 11
    assert any(item["employee_id"] == "EMP031" for item in allocations)
    for brand_number in range(1, 9):
        brand_id = f"BR{brand_number:03d}"
        assert sum(item["brand_id"] == brand_id for item in allocations) == 1
    availability = list(fake_db["employee_availability"].documents.values())
    assert any(item["availability_type"] == "approved_leave" for item in availability)
    assert any(item["availability_type"] == "comp_off" for item in fake_db["employee_availability"].documents.values())
    assert len({tuple(item["operating_days"]) for item in fake_db["brand_process_rules"].documents.values()}) > 1
    assert any(item["employee_id"] == "EMP001" and item["date"].date().isoformat() == "2027-01-12" and item["availability_type"] == "approved_leave" for item in availability)


def test_seeded_january_reports_the_intended_insufficient_staffing(monkeypatch):
    database = mongomock.MongoClient(tz_aware=True).get_database("seeded_roster")
    monkeypatch.setattr(seed_database, "get_database", lambda: database)
    seed_database.seed_database()
    result = RosterGenerator(get_repositories(database), time_limit_seconds=5).generate(2027, 1)
    assert result["status"] == "INFEASIBLE"
    assert any(item.get("brand_id") == "BR001" and item.get("date").isoformat() == "2027-01-12" and item.get("shortage") == 1
               for item in result["diagnostics"])
    database["employee_availability"].delete_one({"availability_id": "AV001"})
    feasible = RosterGenerator(get_repositories(database), time_limit_seconds=5).generate(2027, 1)
    assert feasible["status"] in {"OPTIMAL", "FEASIBLE"}
    assert len(feasible["assignments"]) > 1000
