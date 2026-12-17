def test_employee_crud_and_reference_validation(client):
    missing_pod = client.post("/api/employees", json={
        "employee_id": "EMP001", "name": "Aarav Sharma", "email": "aarav@example.test", "pod_id": "POD99",
    })
    assert missing_pod.status_code == 422

    pod = client.post("/api/pods", json={"pod_id": "POD01", "pod_name": "North"})
    assert pod.status_code == 201
    created = client.post("/api/employees", json={
        "employee_id": "EMP001", "name": "Aarav Sharma", "email": "aarav@example.test", "pod_id": "POD01",
    })
    assert created.status_code == 201
    assert created.json()["data"]["employee_id"] == "EMP001"

    duplicate = client.post("/api/employees", json={
        "employee_id": "EMP001", "name": "Aarav Sharma", "email": "aarav@example.test", "pod_id": "POD01",
    })
    assert duplicate.status_code == 409

    fetched = client.get("/api/employees/EMP001")
    assert fetched.status_code == 200
    assert fetched.json()["data"]["pod_id"] == "POD01"
    assert client.delete("/api/pods/POD01").status_code == 422

    updated = client.put("/api/employees/EMP001", json={
        "employee_id": "EMP001", "name": "Aarav S.", "email": "aarav@example.test", "pod_id": "POD01",
    })
    assert updated.status_code == 200
    assert updated.json()["data"]["name"] == "Aarav S."

    assert client.delete("/api/employees/EMP001").status_code == 204
    assert client.get("/api/employees/EMP001").status_code == 404


def test_health_and_openapi(client):
    assert client.get("/api/health").json()["status"] == "ok"
    spec = client.get("/openapi.json").json()
    assert "/api/employees" in spec["paths"]
    assert "/api/working-rules" in spec["paths"]
    assert "/api/dashboard/summary" in spec["paths"]


def test_dashboard_summary_reports_seedable_data_collections(client):
    response = client.get("/api/dashboard/summary")
    assert response.status_code == 200
    assert response.json()["data"]["counts"]["employees"] == 0
