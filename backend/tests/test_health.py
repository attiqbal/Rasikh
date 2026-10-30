from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_ok() -> None:
    r = client.get("/api/v1/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_health_leaks_no_secrets() -> None:
    body = client.get("/api/v1/health").text.lower()
    assert "password" not in body and "database_url" not in body
