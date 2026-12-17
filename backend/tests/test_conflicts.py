from app.services.conflicts.conflict_manager import ConflictManager
from app.services.roster.roster_manager import RosterManager
from tests.test_roster_manager import prepare_repositories


def test_conflict_recommendation_and_cpsat_proposal(database):
    repositories = prepare_repositories(database)
    repositories["employees"].create({"employee_id": "EMP002", "name": "Aanya Verma", "email": "aanya@example.test",
        "pod_id": "POD01", "employment_status": "active", "daily_capacity": 3, "weekly_working_days": 6,
        "weekly_off_policy": {"type": "rotational", "required_off_days": 1, "preferred_days": []}, "skills": ["CS"]})
    repositories["allocations"].create({"allocation_id": "AL002", "employee_id": "EMP002", "brand_id": "BR001", "process_ids": ["CS"],
        "effective_from": "2027-01-01", "daily_capacity": 3, "status": "active", "approved": True})
    roster_manager = RosterManager(repositories, time_limit_seconds=5)
    generated = roster_manager.generate(2027, 6)
    roster_id = generated["roster"]["roster_id"]
    affected_entry = next(x for x in generated["entries"] if x["assignments"])
    day = affected_entry["date"]
    repositories["availability"].create({"availability_id": "AV-EMP1", "employee_id": affected_entry["employee_id"], "date": day,
        "availability_type": "approved_leave", "approval_status": "approved", "reason": "Approved leave after draft"})
    validation = roster_manager.validate(roster_id)
    gap = next(x for x in validation["conflicts"] if x.get("conflict_type") == "availability_violation")

    conflict_manager = ConflictManager(repositories, roster_manager)
    ranked = conflict_manager.recommendations(gap["conflict_id"])
    assert any(x["employee_id"] == "EMP002" for x in ranked["candidates"])
    proposal = conflict_manager.propose_resolution(gap["conflict_id"])
    assert proposal["solver_status"] in {"OPTIMAL", "FEASIBLE"}
    assert proposal["roster"]["parent_roster_id"] == roster_id
    assert proposal["comparison"]["added_assignments"]
    assert repositories["conflicts"].get(gap["conflict_id"])["status"] == "Pending Approval"
    revision_id = proposal["roster"]["roster_id"]
    roster_manager.request_approval(revision_id)
    roster_manager.approve(revision_id, "manager-001")
    roster_manager.publish(revision_id)
    assert repositories["conflicts"].get(gap["conflict_id"])["status"] == "Auto-resolved"
