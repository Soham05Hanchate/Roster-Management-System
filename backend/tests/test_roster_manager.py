from app.api.dependencies import get_repositories
from app.core.exceptions import ConcurrentUpdateError, InvalidReferenceError
from app.core.exceptions import ConcurrentUpdateError, InvalidReferenceError
from app.services.roster.roster_manager import RosterManager


def prepare_repositories(database):
    repos = get_repositories(database)
    repos["employees"].create({"employee_id": "EMP001", "name": "Aarav Sharma", "email": "aarav@example.test",
                               "pod_id": "POD01", "role": "Associate", "employment_status": "active", "daily_capacity": 3,
                               "weekly_working_days": 6, "weekly_off_policy": {"type": "rotational", "required_off_days": 1, "preferred_days": []}, "skills": ["CS"]})
    repos["brands"].create({"brand_id": "BR001", "brand_name": "Mango Grove", "status": "active"})
    repos["processes"].create({"process_id": "CS", "process_name": "Customer Support", "status": "active"})
    repos["allocations"].create({"allocation_id": "AL001", "employee_id": "EMP001", "brand_id": "BR001", "process_ids": ["CS"],
                                "effective_from": "2027-01-01", "effective_to": None, "daily_capacity": 3, "priority": 1, "status": "active", "approved": True})
    repos["working-rules"].create({"rule_id": "WR001", "brand_id": "BR001", "process_id": "CS", "operating_days": [0, 1, 2, 3, 4],
                                  "works_on_public_holidays": False, "minimum_staffing": 1, "maximum_staffing": 1,
                                  "workload_per_assignment": 1, "effective_from": "2027-01-01", "effective_to": None, "special_date_overrides": []})
    return repos


def test_month_generation_validation_approval_and_publishing(database):
    manager = RosterManager(prepare_repositories(database), time_limit_seconds=5)
    result = manager.generate(2027, 6)
    roster_id = result["roster"]["roster_id"]
    assert result["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    assert result["roster"]["status"] == "Validated"
    assert len(result["entries"]) == 30

    pending = manager.request_approval(roster_id)
    assert pending["status"] == "Pending Approval"
    approved = manager.approve(roster_id, "manager-001")
    assert approved["approved_by"] == "manager-001"
    published = manager.publish(roster_id)
    assert published["status"] == "Published"
    assert published["approved_by"] == "manager-001"


def test_partial_regeneration_freezes_unaffected_dates(database):
    manager = RosterManager(prepare_repositories(database), time_limit_seconds=5)
    result = manager.generate(2027, 6)
    parent_id = result["roster"]["roster_id"]
    original = {str(row["date"]): row["assignments"] for row in result["entries"]}
    revision = manager.adjust(parent_id, [result["entries"][0]["date"]], "Cover updated availability")
    assert revision["roster"]["parent_roster_id"] == parent_id
    assert revision["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    regenerated = {str(row["date"]): row["assignments"] for row in revision["entries"]}
    for date_key, assignments in original.items():
        if date_key != str(result["entries"][0]["date"]):
            assert regenerated[date_key] == assignments


def test_manual_edit_revalidates_and_rejects_stale_write(database):
    manager = RosterManager(prepare_repositories(database), time_limit_seconds=5)
    generated = manager.generate(2027, 6)
    roster_id = generated["roster"]["roster_id"]
    entry = next(x for x in generated["entries"] if x["assignments"])
    expected = manager.repositories["roster-entries"].get(entry["roster_entry_id"])["updated_at"]
    result = manager.update_entry(roster_id, entry["roster_entry_id"], {"working_status": "weekly_off", "assignments": [],
        "modification_reason": "Manual leave coverage adjustment"}, expected_updated_at=expected)
    assert result["valid"] is False
    assert any(x["conflict_type"] == "coverage_shortage" for x in result["conflicts"])
    try:
        manager.update_entry(roster_id, entry["roster_entry_id"], {"working_status": "weekly_off", "assignments": [],
            "modification_reason": "Stale attempt"}, expected_updated_at=expected)
    except ConcurrentUpdateError:
        pass
    else:
        raise AssertionError("stale roster write should be rejected")


def test_invalid_roster_cannot_be_published(database):
    manager = RosterManager(prepare_repositories(database), time_limit_seconds=5)
    roster_id = manager.generate(2027, 6)["roster"]["roster_id"]
    manager.request_approval(roster_id)
    manager.approve(roster_id, "manager-001")
    entry = next(x for x in manager.repositories["roster-entries"].list_for_roster(roster_id) if x.get("assignments"))
    manager.update_entry(roster_id, entry["roster_entry_id"], {"working_status": "weekly_off", "assignments": [],
        "modification_reason": "Remove required shift"})
    try:
        manager.publish(roster_id)
    except InvalidReferenceError:
        pass
    else:
        raise AssertionError("critical validation findings must prevent publication")


def test_http_roster_workflow_exposes_generation_coverage_and_publish(client, database):
    prepare_repositories(database)
    generated = client.post("/api/rosters/generate", json={"month": 6, "year": 2027, "created_by": "test-manager"})
    assert generated.status_code == 200
    roster_id = generated.json()["roster"]["roster_id"]
    assert client.get(f"/api/rosters/{roster_id}/entries").status_code == 200
    coverage = client.get(f"/api/rosters/{roster_id}/coverage").json()["data"]
    assert len(coverage) == 22
    assert all(row["required_staffing"] == row["actual_staffing"] == 1 for row in coverage)
    assert client.post(f"/api/rosters/{roster_id}/request-approval").status_code == 200
    assert client.post(f"/api/rosters/{roster_id}/approve", json={"manager_id": "manager-001"}).status_code == 200
    assert client.post(f"/api/rosters/{roster_id}/publish").json()["data"]["status"] == "Published"


def test_manual_edit_api_revalidates_and_rejects_stale_client_timestamp(client, database):
    prepare_repositories(database)
    generated = client.post("/api/rosters/generate", json={"month": 6, "year": 2027})
    roster_id = generated.json()["roster"]["roster_id"]
    entries = client.get(f"/api/rosters/{roster_id}/entries").json()["entries"]
    entry = next(x for x in entries if x["assignments"])
    payload = {"working_status": "weekly_off", "assignments": [], "modification_reason": "Manual coverage change",
               "expected_updated_at": entry["updated_at"]}
    response = client.put(f"/api/rosters/{roster_id}/entries/{entry['roster_entry_id']}", json=payload)
    assert response.status_code == 200
    assert response.json()["valid"] is False
    stale = client.put(f"/api/rosters/{roster_id}/entries/{entry['roster_entry_id']}", json=payload)
    assert stale.status_code == 409


def test_manual_edit_revalidates_and_rejects_stale_write(database):
    manager = RosterManager(prepare_repositories(database), time_limit_seconds=5)
    generated = manager.generate(2027, 6)
    roster_id = generated["roster"]["roster_id"]
    entry = next(x for x in generated["entries"] if x["assignments"])
    expected = manager.repositories["roster-entries"].get(entry["roster_entry_id"])["updated_at"]
    result = manager.update_entry(roster_id, entry["roster_entry_id"], {"working_status": "weekly_off", "assignments": [],
        "modification_reason": "Manual leave coverage adjustment"}, expected_updated_at=expected)
    assert result["valid"] is False
    assert any(x["conflict_type"] == "coverage_shortage" for x in result["conflicts"])
    try:
        manager.update_entry(roster_id, entry["roster_entry_id"], {"working_status": "weekly_off", "assignments": [],
            "modification_reason": "Stale attempt"}, expected_updated_at=expected)
    except ConcurrentUpdateError:
        pass
    else:
        raise AssertionError("stale roster write should be rejected")


def test_invalid_roster_cannot_be_published(database):
    manager = RosterManager(prepare_repositories(database), time_limit_seconds=5)
    roster_id = manager.generate(2027, 6)["roster"]["roster_id"]
    manager.request_approval(roster_id)
    manager.approve(roster_id, "manager-001")
    entry = next(x for x in manager.repositories["roster-entries"].list_for_roster(roster_id) if x.get("assignments"))
    manager.update_entry(roster_id, entry["roster_entry_id"], {"working_status": "weekly_off", "assignments": [],
        "modification_reason": "Remove required shift"})
    try:
        manager.publish(roster_id)
    except InvalidReferenceError:
        pass
    else:
        raise AssertionError("critical validation findings must prevent publication")
