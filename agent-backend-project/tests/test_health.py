import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.main import app


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


def test_health_live_does_not_depend_on_redis(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom() -> str:
        raise RuntimeError("redis down")

    monkeypatch.setattr("app.main._probe_redis", boom)
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_health_ready_returns_503_when_redis_down(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main._probe_database", lambda: "connected")

    def boom() -> str:
        raise RuntimeError("redis down")

    monkeypatch.setattr("app.main._probe_redis", boom)
    response = client.get("/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "unhealthy"
    assert body["details"]["redis"] == "disconnected"
    assert body["details"]["database"] == "connected"
    assert client.get("/health/live").status_code == 200


def test_health_ready_ok_when_all_deps_connected(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("app.main._probe_database", lambda: "connected")
    monkeypatch.setattr("app.main._probe_redis", lambda: "connected")
    response = client.get("/health/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["details"]["database"] == "connected"
    assert body["details"]["redis"] == "connected"
