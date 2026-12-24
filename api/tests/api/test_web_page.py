import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import serve_web_page


@pytest.fixture
def api() -> FastAPI:
    api = FastAPI()

    @api.get("/api/v1/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    return api


def test_page_and_api_share_one_address(api, tmp_path):
    (tmp_path / "index.html").write_text("<h1>Hidden Ingredient Detector</h1>")
    serve_web_page(api, tmp_path)
    client = TestClient(api)

    assert "Hidden Ingredient Detector" in client.get("/").text
    assert client.get("/api/v1/health").json() == {"status": "ok"}


def test_api_works_without_a_built_page(api, tmp_path):
    serve_web_page(api, tmp_path / "missing")
    client = TestClient(api)

    assert client.get("/").status_code == 404
    assert client.get("/api/v1/health").status_code == 200
