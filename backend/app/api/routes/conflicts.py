from fastapi import Depends

from app.api.crud import build_crud_router
from app.api.dependencies import get_conflict_manager, get_repositories
from app.schemas.conflict import ConflictRead

router = build_crud_router("conflicts", "conflicts", "conflict_id", ConflictRead, list_enabled=False)


@router.get("", summary="List conflicts belonging to existing rosters")
def list_conflicts(repositories=Depends(get_repositories)):
    roster_ids = [roster["roster_id"] for roster in repositories["rosters"].list()]
    return {"data": repositories["conflicts"].list({"roster_id": {"$in": roster_ids}})}


@router.post("/{conflict_id}/recommendations", summary="Rank eligible backup candidates")
def conflict_recommendations(conflict_id: str, manager=Depends(get_conflict_manager)):
    return manager.recommendations(conflict_id)


@router.post("/{conflict_id}/resolve", summary="Propose a CP-SAT checked adjustment")
def resolve_conflict(conflict_id: str, manager=Depends(get_conflict_manager)):
    result = manager.propose_resolution(conflict_id)
    result.pop("entries", None)
    return result
