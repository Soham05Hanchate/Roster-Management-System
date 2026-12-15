"""Read-only operational summary for the foundation dashboard endpoint."""


class DashboardService:
    def __init__(self, repositories: dict[str, object]):
        self.repositories = repositories

    def summary(self) -> dict:
        entities = ("employees", "brands", "processes", "pods", "allocations", "working-rules", "availability", "holidays")
        counts = {entity: len(self.repositories[entity].list()) for entity in entities}
        active_employees = sum(row.get("employment_status") == "active" for row in self.repositories["employees"].list())
        open_conflicts = sum(row.get("status") == "Open" for row in self.repositories["conflicts"].list())
        return {"counts": counts, "active_employees": active_employees, "open_conflicts": open_conflicts}
