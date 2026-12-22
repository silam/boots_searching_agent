from fastapi.testclient import TestClient

from app.api.main import app


def test_metrics_endpoint_returns_prometheus_exposition():
    client = TestClient(app)
    client.get("/metrics")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "text/plain" in response.headers["content-type"]
    assert "http_requests_total" in response.text
