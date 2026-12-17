from fastapi import Depends, HTTPException, Response, status

from app.api.crud import build_crud_router
from app.api.dependencies import get_roster_manager
from app.schemas.roster import (RosterRead, RosterEntryRead, RosterGenerateRequest,
    RosterEntryUpdateRequest, RosterAdjustmentRequest, RosterApprovalRequest, RosterRejectionRequest)

router = build_crud_router("rosters", "rosters", "roster_id", RosterRead, delete_enabled=False)
entries_router = build_crud_router("roster-entries", "roster-entries", "roster_entry_id", RosterEntryRead)


@router.post("/generate", summary="Generate and validate a monthly draft roster")
def generate_roster(payload: RosterGenerateRequest, manager=Depends(get_roster_manager)):
    result = manager.generate(payload.year, payload.month, payload.created_by)
    # Entries are persisted and fetched by the UI after selecting the new roster.
    # Keep the generation response small for months with many employees and days.
    result["entry_count"] = len(result.pop("entries", []))
    return result


@router.delete("/{roster_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an unapproved draft roster and its dependent records")
def delete_draft_roster(roster_id: str, manager=Depends(get_roster_manager)):
    manager.delete_draft(roster_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{roster_id}/entries", summary="List entries for a roster")
def list_roster_entries(roster_id: str, manager=Depends(get_roster_manager)):
    return {"data": manager.repositories["rosters"].get(roster_id),
            "entries": manager.repositories["roster-entries"].list_for_roster(roster_id)}


@router.get("/{roster_id}/coverage", summary="Return required and actual coverage")
def roster_coverage(roster_id: str, manager=Depends(get_roster_manager)):
    return {"data": manager.coverage(roster_id)}


@router.post("/{roster_id}/validate", summary="Run independent roster validation")
def validate_roster(roster_id: str, manager=Depends(get_roster_manager)):
    return manager.validate(roster_id)


@router.put("/{roster_id}/entries/{entry_id}", summary="Manually edit a roster entry")
def edit_roster_entry(roster_id: str, entry_id: str, payload: RosterEntryUpdateRequest, manager=Depends(get_roster_manager)):
    values = payload.model_dump(exclude={"expected_updated_at"})
    return manager.update_entry(roster_id, entry_id, values, payload.expected_updated_at)


@router.post("/{roster_id}/adjust", summary="Propose a partial roster regeneration")
def adjust_roster(roster_id: str, payload: RosterAdjustmentRequest, manager=Depends(get_roster_manager)):
    result = manager.adjust(roster_id, payload.affected_dates, payload.reason)
    result.pop("entries", None)
    return result


@router.post("/{roster_id}/request-approval", summary="Submit a validated roster for manager approval")
def request_approval(roster_id: str, manager=Depends(get_roster_manager)):
    return {"data": manager.request_approval(roster_id)}


@router.post("/{roster_id}/approve", summary="Approve a roster awaiting approval")
def approve_roster(roster_id: str, payload: RosterApprovalRequest, manager=Depends(get_roster_manager)):
    return {"data": manager.approve(roster_id, payload.manager_id)}


@router.post("/{roster_id}/reject", summary="Reject a roster awaiting approval")
def reject_roster(roster_id: str, payload: RosterRejectionRequest, manager=Depends(get_roster_manager)):
    return {"data": manager.reject(roster_id, payload.manager_id, payload.reason)}


@router.post("/{roster_id}/publish", summary="Publish an approved, independently validated roster")
def publish_roster(roster_id: str, manager=Depends(get_roster_manager)):
    return {"data": manager.publish(roster_id)}
