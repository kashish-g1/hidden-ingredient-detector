import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_label_text_returns_a_summary(client):
    response = client.post(
        "/api/v1/scans/text", json={"text": "Flour, sugar, chocolate (cocoa, dextrose)"}
    )

    assert response.status_code == 200
    result = response.json()
    assert result["summary"]["sugars"] == ["sugar", "dextrose"]
    assert result["matches"][1]["inside"] == "chocolate"
    assert len(result["ingredients"]) == 3


@pytest.mark.parametrize(
    "body",
    [{}, {"text": ""}, {"text": "   "}, {"text": "a" * 5001}, {"text": 42}],
    ids=["missing", "empty", "only spaces", "too long", "not text"],
)
def test_bad_input_is_rejected(client, body):
    response = client.post("/api/v1/scans/text", json=body)

    assert response.status_code == 422


def test_extremely_nested_brackets_do_not_crash(client):
    text = "(" * 2000 + "sugar" + ")" * 2000

    response = client.post("/api/v1/scans/text", json={"text": text})

    assert response.status_code == 200
    assert response.json()["summary"]["sugars"] == ["sugar"]