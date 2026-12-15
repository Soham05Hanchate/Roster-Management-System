"""MongoDB client lifecycle and database access."""

from functools import lru_cache

from pymongo import MongoClient
from pymongo.database import Database

from app.core.config import get_settings


@lru_cache
def get_mongo_client() -> MongoClient:
    settings = get_settings()
    return MongoClient(settings.mongo_uri, serverSelectionTimeoutMS=3000, tz_aware=True)


def get_database() -> Database:
    return get_mongo_client()[get_settings().mongo_database]


@lru_cache(maxsize=1)
def ensure_default_database_indexes() -> None:
    """Create indexes once on first API database use, including pre-seed deployments."""
    from app.database.indexes import ensure_indexes

    ensure_indexes(get_database())


def close_mongo_client() -> None:
    get_mongo_client().close()
    get_mongo_client.cache_clear()
