from fastapi import APIRouter

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Service health")
def health():
    return {"status": "ok", "service": "datastraw-roster-api"}
