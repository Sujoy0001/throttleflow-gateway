
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "server is working..."
    }


def test_health_endpoint():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok"
    }


def test_ready_endpoint():
    response = client.get("/ready")

    assert response.status_code in (200, 503)

    data = response.json()

    assert "redis" in data
    assert "postgres" in data

    assert data["redis"] in ("ok", "down")
    assert data["postgres"] in ("ok", "down")
