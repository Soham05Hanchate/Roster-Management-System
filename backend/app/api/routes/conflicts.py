from fastapi import Depends

from app.api.crud import build_crud_router
from app.api.dependencies import get_conflict_manager
from app.schemas.conflict import ConflictRead

router = build_crud_router("conflicts", "conflicts", "conflict_id", ConflictRead)


@router.post("/{conflict_id}/recommendations", summary="Rank eligible backup candidates")
def conflict_recommendations(conflict_id: str, manager=Depends(get_conflict_manager)):
    return manager.recommendations(conflict_id)


@router.post("/{conflict_id}/resolve", summary="Propose a CP-SAT checked adjustment")
def resolve_conflict(conflict_id: str, manager=Depends(get_conflict_manager)):
    result = manager.propose_resolution(conflict_id)
    result.pop("entries", None)
    return result
