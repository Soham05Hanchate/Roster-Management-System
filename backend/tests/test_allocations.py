from datetime import date

from app.models.allocation import Allocation


def test_allocation_rejects_reversed_effective_dates():
    try:
        Allocation(allocation_id="AL1", employee_id="EMP1", brand_id="BR1", process_ids=["CS"],
                   effective_from=date(2027, 2, 1), effective_to=date(2027, 1, 1))
    except ValueError as error:
        assert "effective_to" in str(error)
    else:
        raise AssertionError("reversed allocation dates should fail validation")


def test_allocation_crud_checks_entity_relationships(client):
    client.post("/api/pods", json={"pod_id": "POD01", "pod_name": "North"})
    client.post("/api/employees", json={
        "employee_id": "EMP001", "name": "Aarav Sharma", "email": "aarav@example.test", "pod_id": "POD01",
    })
    client.post("/api/brands", json={"brand_id": "BR001", "brand_name": "Mango Grove"})
    client.post("/api/processes", json={"process_id": "CS", "process_name": "Customer Support"})
    payload = {
        "allocation_id": "AL001", "employee_id": "EMP001", "brand_id": "BR001", "process_ids": ["CS"],
        "effective_from": "2027-01-01", "daily_capacity": 2,
    }
    created = client.post("/api/allocations", json=payload)
    assert created.status_code == 201
    assert created.json()["data"]["process_ids"] == ["CS"]
    assert client.get("/api/allocations/AL001").status_code == 200
    assert client.delete("/api/allocations/AL001").status_code == 204

    payload["allocation_id"] = "AL002"
    payload["process_ids"] = ["UNKNOWN"]
    assert client.post("/api/allocations", json=payload).status_code == 422
