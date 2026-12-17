"""FastAPI application entry point."""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pymongo.errors import PyMongoError

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import ConcurrentUpdateError, DuplicateEntityError, InvalidReferenceError, NotFoundError
from app.core.logging import configure_logging

configure_logging()
settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.1.0", description="Phase 1 data management API. OpenAPI docs are available at /docs.")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
                   allow_methods=["*"], allow_headers=["*"])
app.include_router(api_router, prefix=settings.api_prefix)


@app.exception_handler(NotFoundError)
async def not_found_handler(_: Request, exc: NotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


@app.exception_handler(DuplicateEntityError)
async def duplicate_handler(_: Request, exc: DuplicateEntityError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(ConcurrentUpdateError)
async def concurrent_update_handler(_: Request, exc: ConcurrentUpdateError):
    return JSONResponse(status_code=409, content={"detail": str(exc)})


@app.exception_handler(InvalidReferenceError)
async def reference_handler(_: Request, exc: InvalidReferenceError):
    return JSONResponse(status_code=422, content={"detail": str(exc)})


@app.exception_handler(PyMongoError)
async def database_handler(_: Request, exc: PyMongoError):
    return JSONResponse(status_code=503, content={"detail": "Database operation failed", "error": str(exc)})
