from datetime import date

from app.api.dependencies import get_repositories
from app.services.recommendations.recommendation_engine import recommend


def test_candidate_recommendations_filter_leave_and_rank_capacity(database):
    repositories = get_repositories(database)
    for index, capacity in ((1, 2), (2, 5), (3, 4)):
        repositories["employees"].create({"employee_id": f"EMP{index}", "name": f"Person {index}", "email": f"p{index}@example.test",
            "pod_id": "POD1", "employment_status": "active", "daily_capacity": capacity, "weekly_working_days": 6,
            "weekly_off_policy": {"type": "rotational", "required_off_days": 1, "preferred_days": []}, "skills": ["CS"]})
        repositories["allocations"].create({"allocation_id": f"AL{index}", "employee_id": f"EMP{index}", "brand_id": "BR1",
            "process_ids": ["CS"], "effective_from": "2027-01-01", "daily_capacity": capacity, "status": "active", "approved": True})
    repositories["availability"].create({"availability_id": "AV2", "employee_id": "EMP2", "date": date(2027, 1, 12),
        "availability_type": "approved_leave", "approval_status": "approved", "reason": "leave"})
    result = recommend(repositories, "BR1", "CS", date(2027, 1, 12), monthly_workloads={"EMP1": 7, "EMP3": 2}, exclude_employee_id="EMP1")
    assert [x["employee_id"] for x in result["candidates"]] == ["EMP3"]
    assert "EMP2" in result["excluded_candidates"]
    assert result["candidates"][0]["score_breakdown"]["qualification"] == 30
