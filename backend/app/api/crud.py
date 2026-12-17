"""Factory for consistent CRUD routers across entity collections."""

from typing import Type

from fastapi import APIRouter, Depends, Response, status
from pydantic import BaseModel

from app.api.dependencies import get_data_service, get_repositories
from app.core.exceptions import InvalidReferenceError


def build_crud_router(path: str, entity: str, id_field: str, schema: Type[BaseModel],
                      delete_enabled: bool = True, list_enabled: bool = True) -> APIRouter:
    router = APIRouter(prefix=f"/{path}", tags=[path.replace("-", " ").title()])

    if list_enabled:
        @router.get("")
        def list_records(repositories=Depends(get_repositories)):
            return {"data": repositories[entity].list()}

    @router.post("", status_code=status.HTTP_201_CREATED)
    def create_record(payload: schema, repositories=Depends(get_repositories), service=Depends(get_data_service)):
        service.validate_references(entity, payload.model_dump(mode="json"))
        return {"data": repositories[entity].create(payload.model_dump(mode="python")), "message": "created"}

    @router.get("/{business_id}")
    def get_record(business_id: str, repositories=Depends(get_repositories)):
        return {"data": repositories[entity].get(business_id)}

    @router.put("/{business_id}")
    def update_record(business_id: str, payload: schema, repositories=Depends(get_repositories), service=Depends(get_data_service)):
        values = payload.model_dump(mode="json")
        if values.get(id_field) != business_id:
            raise InvalidReferenceError(f"{id_field} in body must match path")
        service.validate_references(entity, values)
        return {"data": repositories[entity].update(business_id, payload.model_dump(mode="python")), "message": "updated"}

    if delete_enabled:
        @router.delete("/{business_id}", status_code=status.HTTP_204_NO_CONTENT)
        def delete_record(business_id: str, repositories=Depends(get_repositories), service=Depends(get_data_service)):
            service.validate_delete(entity, business_id)
            repositories[entity].delete(business_id)
            return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
