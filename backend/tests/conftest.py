import mongomock
import pytest
from fastapi.testclient import TestClient

from app.api.dependencies import get_repositories
from app.main import app


@pytest.fixture
def database():
    return mongomock.MongoClient(tz_aware=True).get_database("test_roster")


@pytest.fixture
def client(database):
    app.dependency_overrides[get_repositories] = lambda: get_repositories(database)
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
