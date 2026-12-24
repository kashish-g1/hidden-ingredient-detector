import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.main import app
from app.pipeline.ocr import OcrLine
from app.pipeline.photo import MAX_BYTES
from app.pipeline.run import BUSY, BusyError
from app.routes import scans
from app.routes.dependencies import get_ocr


class FakeOcr:
    """Returns lines we choose, so the tests are fast and predictable."""

    def __init__(self, *lines: str, confidence: float = 1) -> None:
        self.lines = lines
        self.confidence = confidence

    def read(self, image) -> list[OcrLine]:
        return [
            OcrLine(text=line, confidence=self.confidence, box=[])
            for line in self.lines
        ]


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def make_photo(text: str = "") -> bytes:
    image = Image.new("RGB", (1000, 200), "white")
    font = ImageFont.load_default(size=40)
    ImageDraw.Draw(image).text((40, 60), text, fill="black", font=font)
    file = io.BytesIO()
    image.save(file, "PNG")
    return file.getvalue()


def upload(client, data: bytes):
    return client.post("/api/v1/scans", files={"photo": ("label.png", data)})


def test_sugars_are_found_in_a_photo(client):
    response = upload(client, make_photo("Ingredients: wheat flour, sugar, salt"))

    assert response.status_code == 200
    result = response.json()
    assert result["summary"]["sugars"] == ["sugar"]
    assert result["summary"]["first_position"] == 2
    assert result["rating"]["concern"] == "high"
    assert result["text"] == "wheat flour, sugar, salt"
    assert result["warnings"] == []


def test_allergens_are_found_in_the_list_and_in_the_warning(client):
    app.dependency_overrides[get_ocr] = lambda: FakeOcr(
        "Ingredients: wheat flour, sugar", "Contains gluten. May contain traces of nut."
    )

    result = upload(client, make_photo()).json()

    assert result["allergens"] == {
        "contains": [{"name": "gluten", "found_in": ["wheat flour"]}],
        "may_contain": [{"name": "nuts", "found_in": []}],
    }


def test_missing_heading_gives_a_warning(client):
    app.dependency_overrides[get_ocr] = lambda: FakeOcr("wheat flour, honey")

    result = upload(client, make_photo()).json()

    assert result["summary"]["sugars"] == ["honey"]
    assert len(result["warnings"]) == 1


def test_unclear_text_gives_a_warning(client):
    app.dependency_overrides[get_ocr] = lambda: FakeOcr(
        "Ingredients: flour, honey", confidence=0.7
    )

    result = upload(client, make_photo()).json()

    assert result["summary"]["sugars"] == ["honey"]
    assert result["rating"] is None
    assert "hard to read" in result["warnings"][0]


@pytest.mark.parametrize(
    "ocr",
    [FakeOcr(), FakeOcr("#!", "%?", confidence=0.3)],
    ids=["no text", "unreadable text"],
)
def test_photo_without_readable_text_is_rejected(client, ocr):
    app.dependency_overrides[get_ocr] = lambda: ocr

    response = upload(client, make_photo())

    assert response.status_code == 422
    assert "couldn't read any text" in response.json()["detail"]


@pytest.mark.parametrize(
    ("data", "message"),
    [(b"not a photo", "JPEG, PNG or WebP"), (b"x" * (MAX_BYTES + 1), "5 MB")],
    ids=["wrong type", "too big"],
)
def test_unusable_file_is_rejected(client, data, message):
    response = upload(client, data)

    assert response.status_code == 422
    assert message in response.json()["detail"]


@pytest.mark.parametrize("size", ["10000000000", ""], ids=["huge", "unknown"])
def test_huge_request_is_refused_before_it_arrives(client, size):
    page = "https://kashish-g1.github.io"

    response = client.post(
        "/api/v1/scans", headers={"Content-Length": size, "Origin": page}
    )

    assert response.status_code == 413
    assert "5 MB" in response.json()["detail"]
    assert response.headers["access-control-allow-origin"] == page


def test_missing_photo_is_rejected(client):
    assert client.post("/api/v1/scans").status_code == 422


def test_busy_server_asks_people_to_try_again(client, monkeypatch):
    def refuse(*args):
        raise BusyError(BUSY)

    monkeypatch.setattr(scans, "scan_photo", refuse)

    response = upload(client, make_photo())

    assert response.status_code == 503
    assert response.json()["detail"] == BUSY
