"""Cross-entity reference checks for CRUD operations."""

from app.core.exceptions import InvalidReferenceError, NotFoundError


class DataManagementService:
    def __init__(self, repositories: dict[str, object]):
        self.repositories = repositories

    def validate_references(self, entity: str, payload: dict) -> None:
        references: list[tuple[str, str]] = []
        if entity == "employees":
            references = [("pods", payload["pod_id"])]
        elif entity == "pods":
            if payload.get("pod_lead_employee_id"):
                references = [("employees", payload["pod_lead_employee_id"])]
        elif entity == "allocations":
            references = [("employees", payload["employee_id"]), ("brands", payload["brand_id"])]
            references.extend(("processes", process_id) for process_id in payload["process_ids"])
        elif entity == "working-rules":
            references = [("brands", payload["brand_id"]), ("processes", payload["process_id"])]
        elif entity == "availability":
            references = [("employees", payload["employee_id"])]
        elif entity == "holidays":
            references = [("brands", brand_id) for brand_id in payload.get("applicable_brand_ids", [])]
        elif entity == "roster-entries":
            references = [("rosters", payload["roster_id"]), ("employees", payload["employee_id"])]
            for assignment in payload.get("assignments", []):
                references.extend([("brands", assignment["brand_id"]), ("processes", assignment["process_id"])])
        elif entity == "conflicts":
            references = [("rosters", payload["roster_id"])]
            for field, target in (("employee_id", "employees"), ("brand_id", "brands"), ("process_id", "processes")):
                if payload.get(field):
                    references.append((target, payload[field]))

        for target, identifier in references:
            try:
                self.repositories[target].get(identifier)
            except NotFoundError as exc:
                raise InvalidReferenceError(f"{entity} references unknown {target} id '{identifier}'") from exc
