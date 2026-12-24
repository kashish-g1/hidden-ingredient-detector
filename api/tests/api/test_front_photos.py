import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.main import app

LABEL = "Wheat flour, sugar, honey, salt"


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def draw_front(*texts: tuple[int, int, str]) -> bytes:
    image = Image.new("RGB", (1200, 700), "white")
    font = ImageFont.load_default(size=60)
    for left, top, text in texts:
        ImageDraw.Draw(image).text((left, top), text, fill="black", font=font)
    file = io.BytesIO()
    image.save(file, "PNG")
    return file.getvalue()


def upload(client, photo: bytes, ingredients: str = LABEL):
    return client.post(
        "/api/v1/claims",
        files={"photo": ("front.png", photo)},
        data={"ingredients": ingredients},
    )


def test_claims_in_a_photo_are_checked(client):
    photo = draw_front(
        (60, 60, "Made with real honey"),
        (60, 400, "NO ADDED"),
        (110, 470, "SUGAR"),
        (800, 400, "NO"),
        (750, 470, "MAIDA"),
    )

    response = upload(client, photo)

    assert response.status_code == 200
    found = {claim["quote"]: claim["verdict"] for claim in response.json()["claims"]}
    assert found == {
        "NO ADDED SUGAR": "conflicts",
        "Made with real honey": "fits",
        "NO MAIDA": "unclear",
    }


def test_the_back_of_the_packet_is_rejected(client):
    response = upload(client, draw_front((60, 60, "Ingredients: oats, honey")))

    assert response.status_code == 422
    assert "photograph the front" in response.json()["detail"]


def test_a_front_without_text_is_rejected(client):
    response = upload(client, draw_front())

    assert response.status_code == 422
    assert "couldn't read any text" in response.json()["detail"]


def test_missing_ingredients_are_rejected(client):
    assert upload(client, draw_front(), ingredients=" ").status_code == 422
