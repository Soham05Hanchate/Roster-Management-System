from fastapi import APIRouter, Depends

from app.api.dependencies import get_dashboard_service

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", summary="Get foundation data counts")
def dashboard_summary(service=Depends(get_dashboard_service)):
    return {"data": service.summary()}
