"""Roster persistence, validation, revision, approval, and publishing workflow."""

from datetime import datetime, timezone
from collections import Counter

from app.core.exceptions import ConcurrentUpdateError, InvalidReferenceError, NotFoundError
from app.services.roster.roster_generator import RosterGenerator
from app.services.roster.input_builder import RosterInputBuilder, as_date
from app.services.roster.demand_builder import build_demand
from app.services.validation.validator import validate_roster
from app.utils.date_utils import to_mongo_compatible
from app.utils.id_generator import new_business_id


class RosterManager:
    def __init__(self, repositories: dict[str, object], time_limit_seconds: int = 20):
        self.repositories = repositories
        self.generator = RosterGenerator(repositories, time_limit_seconds)
        self.input_builder = RosterInputBuilder(repositories)

    def generate(self, year: int, month: int, created_by: str = "system") -> dict:
        result = self.generator.generate(year, month)
        roster_id = new_business_id("ROS")
        now = datetime.now(timezone.utc).isoformat()
        roster = self.repositories["rosters"].create({"roster_id": roster_id, "year": year, "month": month,
                    "status": "Draft", "solver_status": result["status"], "generation_version": 1,
                    "generated_at": now, "created_by": created_by, "approved_by": None, "published_at": None,
                    "parent_roster_id": None})
        entries, findings = [], []
        if result["status"] in {"OPTIMAL", "FEASIBLE"} or result.get("assignments"):
            entries = self.generator.make_entries(result["problem"], roster_id, result["assignments"])
            findings = validate_roster(result["problem"], entries)
            self.repositories["roster-entries"].create_many(entries)
            roster = self.repositories["rosters"].update(roster_id, {"status": "Validated" if not self._critical(findings) else "Draft"})
        else:
            findings = [{"conflict_type": "infeasible_roster", "severity": "Critical", "date": x.get("date"),
                         "brand_id": x.get("brand_id"), "process_id": x.get("process_id"),
                         "required_staffing": x.get("required_staffing"), "available_staffing": x.get("available_staffing"),
                         "shortage": x.get("shortage"), "explanation": x.get("reason", "No feasible roster was found.")} for x in result["diagnostics"]]
        saved_conflicts = self.repositories["conflicts"].replace_for_roster(roster_id, findings)
        return {"roster": roster, "entries": entries, "solver_status": result["status"],
                "conflicts": saved_conflicts, "diagnostics": result["diagnostics"]}

    def validate(self, roster_id: str, reset_approval: bool = False) -> dict:
        roster = self.repositories["rosters"].get(roster_id)
        entries = self.repositories["roster-entries"].list_for_roster(roster_id)
        problem = self.input_builder.build(roster["year"], roster["month"])
        findings = validate_roster(problem, entries)
        critical = self._critical(findings)
        changes = {}
        if roster["status"] not in {"Published", "Archived"}:
            changes["status"] = "Draft" if critical else "Validated"
        if reset_approval and roster["status"] not in {"Published", "Archived"}:
            changes["approved_by"] = None
        if changes:
            roster = self.repositories["rosters"].update(roster_id, changes)
        conflicts = self.repositories["conflicts"].replace_for_roster(roster_id, findings)
        return {"roster": roster, "conflicts": conflicts, "valid": not critical}

    def delete_draft(self, roster_id: str) -> None:
        roster = self.repositories["rosters"].get(roster_id)
        if roster.get("status") not in {"Draft", "Validated"} or roster.get("approved_by") or roster.get("published_at"):
            raise InvalidReferenceError("Only unapproved Draft or Validated rosters can be deleted.")
        if any(item.get("parent_roster_id") == roster_id
               for item in self.repositories["rosters"].list() if item.get("roster_id") != roster_id):
            raise InvalidReferenceError("Delete child revisions before deleting this roster.")
        if any(item.get("resolution_roster_id") == roster_id and item.get("roster_id") != roster_id
               for item in self.repositories["conflicts"].list()):
            raise InvalidReferenceError("Another roster conflict references this revision; resolve or remove that reference first.")
        self.repositories["roster-entries"].delete_for_roster(roster_id)
        self.repositories["conflicts"].delete_for_roster(roster_id)
        self.repositories["rosters"].delete(roster_id)

    def coverage(self, roster_id: str) -> list[dict]:
        roster = self.repositories["rosters"].get(roster_id)
        problem = self.input_builder.build(roster["year"], roster["month"])
        counts = Counter()
        for entry in self.repositories["roster-entries"].list_for_roster(roster_id):
            for assignment in entry.get("assignments", []):
                counts[(assignment["brand_id"], assignment["process_id"], as_date(entry["date"]))] += 1
        return [{"brand_id": brand_id, "process_id": process_id, "date": day,
                 "required_staffing": rule["minimum"], "actual_staffing": counts[(brand_id, process_id, day)],
                 "maximum_staffing": rule["maximum"]}
                for (brand_id, process_id, day), rule in build_demand(problem).items()]

    def update_entry(self, roster_id: str, entry_id: str, payload: dict, expected_updated_at=None) -> dict:
        roster = self.repositories["rosters"].get(roster_id)
        if roster["status"] in {"Published", "Archived"}:
            raise InvalidReferenceError("Published or archived rosters cannot be edited; create a proposed revision.")
        entry = self.repositories["roster-entries"].get(entry_id)
        if entry["roster_id"] != roster_id:
            raise NotFoundError(f"Roster entry '{entry_id}' does not belong to roster '{roster_id}'")
        for assignment in payload.get("assignments", []):
            self.repositories["brands"].get(assignment["brand_id"])
            self.repositories["processes"].get(assignment["process_id"])
        changes = {**payload, "modified_manually": True}
        changes["workload"] = sum(x.get("workload_units", 1) for x in payload.get("assignments", []))
        self.repositories["roster-entries"].update(entry_id, changes, expected_updated_at=expected_updated_at)
        return self.validate(roster_id, reset_approval=True)

    def adjust(self, roster_id: str, affected_dates: list, reason: str) -> dict:
        parent = self.repositories["rosters"].get(roster_id)
        if parent["status"] in {"Published", "Archived"}:
            raise InvalidReferenceError("Published rosters are immutable; start an adjustment from a draft revision.")
        frozen_dates = {as_date(x) for x in affected_dates}
        old_entries = self.repositories["roster-entries"].list_for_roster(roster_id)
        frozen_assignments, frozen_work = [], {}
        for entry in old_entries:
            day = as_date(entry["date"])
            if day in frozen_dates:
                continue
            frozen_work[(entry["employee_id"], day)] = bool(entry.get("assignments"))
            frozen_assignments.extend({**assignment, "employee_id": entry["employee_id"], "date": day}
                                      for assignment in entry.get("assignments", []))
        result = self.generator.generate(parent["year"], parent["month"], frozen_assignments, frozen_work)
        revision_id = new_business_id("ROS")
        revision = self.repositories["rosters"].create({"roster_id": revision_id, "year": parent["year"], "month": parent["month"],
                    "status": "Draft", "solver_status": result["status"], "generation_version": parent.get("generation_version", 1) + 1,
                    "generated_at": datetime.now(timezone.utc).isoformat(), "created_by": "adjustment", "approved_by": None,
                    "published_at": None, "parent_roster_id": roster_id, "adjustment_reason": reason})
        entries, findings = [], []
        if result["status"] in {"OPTIMAL", "FEASIBLE"} or result.get("assignments"):
            entries = self.generator.make_entries(result["problem"], revision_id, result["assignments"])
            old_by_key = {(x["employee_id"], as_date(x["date"])): x for x in old_entries}
            for entry in entries:
                day = as_date(entry["date"])
                old_entry = old_by_key.get((entry["employee_id"], day))
                if day not in frozen_dates and old_entry:
                    for field in ("working_status", "modified_manually", "modification_reason"):
                        entry[field] = old_entry.get(field, entry.get(field))
            findings = validate_roster(result["problem"], entries)
            self.repositories["roster-entries"].create_many(entries)
            revision = self.repositories["rosters"].update(revision_id, {"status": "Validated" if not self._critical(findings) else "Draft"})
        else:
            findings = [{"conflict_type": "infeasible_revision", "severity": "Critical", "date": x.get("date"),
                         "brand_id": x.get("brand_id"), "process_id": x.get("process_id"), "required_staffing": x.get("required_staffing"),
                         "available_staffing": x.get("available_staffing"), "shortage": x.get("shortage"),
                         "explanation": x.get("reason", "No feasible adjustment was found.")} for x in result["diagnostics"]]
        conflicts = self.repositories["conflicts"].replace_for_roster(revision_id, findings)
        return {"roster": revision, "entries": entries, "conflicts": conflicts, "solver_status": result["status"],
                "diagnostics": result["diagnostics"], "parent_roster_id": roster_id, "affected_dates": sorted(frozen_dates), "reason": reason}

    def request_approval(self, roster_id: str) -> dict:
        roster = self.repositories["rosters"].get(roster_id)
        if roster["status"] != "Validated":
            raise InvalidReferenceError("Only independently validated rosters can be sent for approval.")
        return self.repositories["rosters"].update(roster_id, {"status": "Pending Approval", "approved_by": None})

    def approve(self, roster_id: str, manager_id: str) -> dict:
        roster = self.repositories["rosters"].get(roster_id)
        if roster["status"] != "Pending Approval":
            raise InvalidReferenceError("Roster must be pending approval before it can be approved.")
        critical = [x for x in self.repositories["conflicts"].list({"roster_id": roster_id}) if x.get("severity") == "Critical" and x.get("status") == "Open"]
        if critical:
            raise InvalidReferenceError("Roster has open critical conflicts and cannot be approved.")
        return self.repositories["rosters"].update(roster_id, {"status": "Validated", "approved_by": manager_id})

    def reject(self, roster_id: str, manager_id: str, reason: str) -> dict:
        roster = self.repositories["rosters"].get(roster_id)
        if roster["status"] != "Pending Approval":
            raise InvalidReferenceError("Roster must be pending approval before it can be rejected.")
        rejected = self.repositories["rosters"].update(roster_id, {"status": "Draft", "approved_by": None,
                                                                     "rejection_reason": f"{manager_id}: {reason}"})
        for conflict in self.repositories["conflicts"].list({"resolution_roster_id": roster_id}):
            if conflict.get("status") == "Pending Approval":
                self.repositories["conflicts"].update(conflict["conflict_id"], {"status": "Rejected"})
        return rejected

    def publish(self, roster_id: str) -> dict:
        roster = self.repositories["rosters"].get(roster_id)
        if roster["status"] != "Validated" or not roster.get("approved_by"):
            raise InvalidReferenceError("Roster must be validated and approved before publishing.")
        result = self.validate(roster_id)
        if not result["valid"]:
            raise InvalidReferenceError("Roster failed final validation and cannot be published.")
        published = self.repositories["rosters"].update(roster_id, {"status": "Published", "published_at": datetime.now(timezone.utc).isoformat()})
        for conflict in self.repositories["conflicts"].list({"resolution_roster_id": roster_id}):
            if conflict.get("status") == "Pending Approval":
                self.repositories["conflicts"].update(conflict["conflict_id"], {"status": "Auto-resolved", "resolved_at": datetime.now(timezone.utc).isoformat()})
        return published

    @staticmethod
    def _critical(findings: list[dict]) -> bool:
        return any(x.get("severity") == "Critical" for x in findings)
