"""Checks the real dictionary against text from real labels."""

import pytest

from app.config import DICTIONARY_DIR
from app.pipeline.detect import build_detector
from app.pipeline.run import scan_text

OAT_CEREAL = """Rolled Oats (25.1%), Candied Fruit and Nut (24%)
{Candied Cranberry (14%), Almonds (10%)}, Sugar, Oat Flour (10.7%),
Edible Vegetable Oil (Palmolein), Rice (4.2%), Whole Wheat (3.9%),
Rice Flour (2.7%), Liquid Glucose, Corn Flour (1.8%), Honey, Malt Extract,
Wheat Bran (0.6%), Wheat Flour (0.5%), lodized Salt, Dextrose,
Barley Flour (0.1%), Vitamins, Raising Agent (INS 500ii),
Minerals, Antioxidant (INS 320)"""


@pytest.fixture(scope="module")
def detector():
    return build_detector(DICTIONARY_DIR)


def test_oat_cereal(detector):
    summary = scan_text(OAT_CEREAL, detector).summary

    assert summary.sugars == [
        "sugar",
        "glucose syrup",
        "honey",
        "malt extract",
        "dextrose",
    ]
    assert summary.possible_sugars == []
    assert summary.worth_checking == ["candied fruit"]
    assert summary.first_position == 3


def test_oat_cereal_is_high_in_sugar(detector):
    result = scan_text(OAT_CEREAL, detector).model_dump()

    assert result["rating"]["concern"] == "high"
    assert result["rating"]["share"] == {"low": 14.8, "high": 22.1}
    assert result["matches"][2]["share"] == {"low": 10.7, "high": 19.0}


@pytest.mark.parametrize(
    "text",
    [
        "lactose-free cream",
        "lactase enzyme",
        "glucose oxidase",
        "honey flavouring",
        "sucralose",
        "guar gum",
        "corn flour",
    ],
)
def test_ingredients_that_are_not_sugars(detector, text):
    assert scan_text(text, detector).matches == []


@pytest.mark.parametrize(
    "text", ["tapioca syrup", "trehalose", "peaches in light syrup", "khand", "shakkar"]
)
def test_less_common_sugars_are_found(detector, text):
    assert len(scan_text(text, detector).matches) == 1
