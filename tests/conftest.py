import pytest
from fastapi.testclient import TestClient
from app.config import settings
from app.main import app


@pytest.fixture
def client(tmp_path):
    settings.database_path = str(tmp_path / "test.sqlite")
    settings.storage_dir = tmp_path / "storage"
    settings.dashboard_api_key = ""
    settings.publishing_enabled = False
    with TestClient(app) as test_client:
        yield test_client
