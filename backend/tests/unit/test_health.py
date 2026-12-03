from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_liveness_returns_ok() -> None:
    response = client.get("/health/live")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_reports_unconfigured_dependencies() -> None:
    response = client.get("/health/ready")

    assert response.status_code in {200, 503}
    assert response.json()["status"] in {"ready", "not_ready"}
    assert set(response.json()["checks"]) == {"database", "opensearch"}


def test_auth_preflight_allows_frontend_origin() -> None:
    response = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": "http://127.0.0.1:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://127.0.0.1:5173"
