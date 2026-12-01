from fastapi.testclient import TestClient

from app import main


def test_health_endpoint_reports_application_liveness():
    with TestClient(main.app) as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_readiness_endpoint_returns_service_unavailable_without_database(
    monkeypatch,
):
    monkeypatch.setattr(main, "is_database_ready", lambda: False)

    with TestClient(main.app) as client:
        response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": "unavailable",
    }


def test_readiness_endpoint_reports_database_connection(monkeypatch):
    monkeypatch.setattr(main, "is_database_ready", lambda: True)

    with TestClient(main.app) as client:
        response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ready",
        "database": "connected",
    }
