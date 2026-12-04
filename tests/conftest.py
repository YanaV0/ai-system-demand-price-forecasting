import pytest
from fastapi.testclient import TestClient

from src.api import app, get_limiter, get_model
from src.limiter import MemoryRateLimiter
from tests.common import TOKEN, FakeModel


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("APP_DEMO_TOKEN", TOKEN)
    limiter = MemoryRateLimiter(limit=3)  # свежий лимитер в каждом тесте
    app.dependency_overrides[get_model] = lambda: FakeModel()
    app.dependency_overrides[get_limiter] = lambda: limiter
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()