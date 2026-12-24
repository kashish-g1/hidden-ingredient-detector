from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_names_the_version():
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "local"}


def test_our_web_page_may_use_the_api_from_its_own_address():
    page = "https://kashish-g1.github.io"

    response = client.get("/api/v1/health", headers={"Origin": page})

    assert response.headers["access-control-allow-origin"] == page


def test_other_web_pages_may_not_use_the_api():
    response = client.get("/api/v1/health", headers={"Origin": "https://example.com"})

    assert "access-control-allow-origin" not in response.headers
