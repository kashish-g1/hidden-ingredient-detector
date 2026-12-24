import io

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont

from app.main import app

TABLE = [
    ("Nutrition facts", "Per serving", "Per 100 g"),
    ("Energy", "81 kcal", "539 kcal"),
    ("Protein", "0.9 g", "6.3 g"),
    ("Carbohydrate", "8.6 g", "57.5 g"),
    ("Total sugars", "8.4 g", "56.3 g"),
    ("Added sugars", "7.5 g", "49.8 g"),
    ("Total fat", "4.6 g", "30.9 g"),
]


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def draw_table(rows: list[tuple[str, ...]], degrees: float = 0) -> bytes:
    image = Image.new("RGB", (1400, 900), "white")
    font = ImageFont.load_default(size=44)
    for number, cells in enumerate(rows):
        for column, text in enumerate(cells):
            place = (100 + 420 * column, 120 + 90 * number)
            ImageDraw.Draw(image).text(place, text, fill="black", font=font)
    file = io.BytesIO()
    image.rotate(degrees, fillcolor="white").save(file, "PNG")
    return file.getvalue()


def upload(client, photo: bytes):
    return client.post("/api/v1/nutrition", files={"photo": ("table.png", photo)})


@pytest.mark.parametrize("degrees", [0, 4, -6])
def test_sugar_in_a_nutrition_table_is_read(client, degrees):
    response = upload(client, draw_table(TABLE, degrees))

    assert response.status_code == 200
    assert response.json() == {
        "total_sugars": 56.3,
        "added_sugars": 49.8,
        "unit": "g",
        "concern": "high",
    }


@pytest.mark.parametrize(
    ("rows", "message"),
    [
        ([], "couldn't find the nutrition table"),
        ([("Ingredients: oats, honey",)], "couldn't find the nutrition table"),
        ([row[:2] for row in TABLE], "couldn't find a column for 100 g"),
        ([row for row in TABLE if row[0] != "Energy"], "couldn't read all"),
    ],
    ids=["no text", "another text", "only for a serving", "a missing row"],
)
def test_other_photos_are_rejected(client, rows, message):
    response = upload(client, draw_table(rows))

    assert response.status_code == 422
    assert message in response.json()["detail"]
