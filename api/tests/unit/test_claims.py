from pathlib import Path

import pytest

from app.pipeline.claims import ClaimCheck, Label, Verdict, build_claim_checker
from app.pipeline.detect import build_detector
from app.pipeline.run import scan_text

DICTIONARY_DIR = Path(__file__).parents[3] / "dictionary"

checker = build_claim_checker(DICTIONARY_DIR)
detector = build_detector(DICTIONARY_DIR)

GRANOLA = """Rolled Oats (25.1%), Candied Fruit and Nut (24%) (Candied Cranberry
(14%), Almonds (10%)), Sugar, Oat Flour (10.7%), Edible Vegetable Oil (Palmolein),
Rice (4.2%), Whole Wheat (3.9%), Rice Flour (2.7%), Liquid Glucose, Corn Flour (1.8%),
Honey, Malt Extract, Wheat Bran (0.6%), Wheat Flour (0.5%), Iodized Salt, Dextrose"""


def check_all(label: str, *front: str) -> list[ClaimCheck]:
    scan = scan_text(label, detector)
    return checker.check(list(front), Label(scan.ingredients, scan.matches))


def check(label: str, front: str) -> ClaimCheck:
    [result] = check_all(label, front)
    return result


def names(result: ClaimCheck) -> list[str]:
    return [finding.name for finding in result.findings]


def test_honey_is_compared_with_the_sugar():
    result = check(GRANOLA, "Made with real honey")

    assert result.verdict == Verdict.FITS
    assert result.share.high == pytest.approx(1.8)
    assert result.instead.name == "Sugar"
    assert result.instead.share.low == pytest.approx(10.7)
    assert result.is_outweighed


def test_every_kind_of_a_food_counts():
    result = check(GRANOLA, "Crunchy oats")

    assert names(result) == ["Rolled Oats", "Oat Flour"]
    assert result.share.low == result.share.high == pytest.approx(35.8)
    assert not result.is_outweighed


def test_without_percentages_the_order_decides():
    assert check("Flour, sugar, honey", "Real honey").is_outweighed
    assert not check("Flour, honey, sugar", "Real honey").is_outweighed
    assert not check("Bun (flour, sugar), honey", "Real honey").is_outweighed


def test_added_sugar_can_have_many_names():
    result = check(GRANOLA, "No added sugar")

    assert result.verdict == Verdict.CONFLICTS
    assert "Honey" in names(result) and "Liquid Glucose" in names(result)
    assert result.share.high < 25


def test_food_that_is_not_in_the_list():
    result = check(GRANOLA, "Real mango")

    assert result.verdict == Verdict.CONFLICTS
    assert result.findings == []


def test_a_flavour_is_not_the_food():
    result = check("Water, sugar, natural mango flavouring substances", "Real mango")

    assert result.verdict == Verdict.CONFLICTS
    assert names(result) == ["natural mango flavouring substances"]


@pytest.mark.parametrize("code", ["INS 211", "INS-211", "INS211", "E211", "211"])
def test_additive_codes_can_be_written_in_many_ways(code):
    result = check(f"Water, sugar, acidity regulator ({code})", "No preservatives")

    assert result.verdict == Verdict.CONFLICTS
    assert names(result) == [code]


def test_cocoa_butter_is_not_butter():
    label = "Refined wheat flour (62%), palm oil, cocoa butter, butter (0.4%)"

    result = check(label, "Butter cookies")

    assert names(result) == ["butter"]
    assert result.instead.name == "palm oil"
    assert result.is_outweighed


@pytest.mark.parametrize(
    ("label", "verdict"),
    [
        ("Potato, palmolein", Verdict.CONFLICTS),
        ("Potato, vegetable oil (palm)", Verdict.CONFLICTS),
        ("Potato, vegetable oil", Verdict.UNCLEAR),
        ("Potato, vegetable oil (sunflower)", Verdict.FITS),
        ("Potato, palm sugar", Verdict.FITS),
    ],
)
def test_palm_oil_can_hide_behind_vegetable_oil(label, verdict):
    assert check(label, "No palm oil").verdict == verdict


@pytest.mark.parametrize(
    ("label", "verdict"),
    [
        ("Refined wheat flour (maida), salt", Verdict.CONFLICTS),
        ("Wheat flour (maida), salt", Verdict.CONFLICTS),
        ("Wheat flour, salt", Verdict.UNCLEAR),
        ("Wheat flour (atta), salt", Verdict.FITS),
        ("Whole wheat flour, rice flour", Verdict.FITS),
    ],
)
def test_maida_can_hide_behind_wheat_flour(label, verdict):
    result = check(label, "0% Maida")

    assert result.verdict == verdict
    assert (result.doubt is not None) == (verdict == Verdict.UNCLEAR)


def test_jaggery_is_not_refined_but_still_a_sugar():
    result = check("Oats, jaggery, ghee", "No refined sugar")

    assert result.verdict == Verdict.FITS
    assert result.instead.name == "jaggery"


def test_dates_make_no_added_sugar_unclear():
    result = check("Dates (55%), almonds, cocoa powder", "No added sugar")

    assert result.verdict == Verdict.UNCLEAR
    assert names(result) == ["Dates"]
    assert "more than half sugar" in result.doubt


def test_a_real_case_from_india():
    """In 2026 India's food regulator questioned these two claims."""
    label = """Whole wheat flour (72.33%), edible vegetable oil, maltodextrin,
    glucose syrup solids, salt"""

    sugar, atta = check_all(label, "100% Atta", "No added sugar")

    assert sugar.verdict == Verdict.CONFLICTS
    assert names(sugar) == ["glucose syrup solids"]
    assert atta.share.high == pytest.approx(72.33)


def test_additives_are_named_with_their_code():
    label = "Mango pulp, preservative (INS 211), colour (INS 102)"

    preservative = check(label, "No preservatives")
    colour = check(label, "No artificial colours")

    assert names(preservative) == ["preservative (INS 211)"]
    assert names(colour) == ["INS 102"]
    assert colour.findings[0].inside == "colour"
    assert colour.findings[0].position == 3


@pytest.mark.parametrize(
    ("front", "words"),
    [
        ("Real honey", "how much of it is inside"),
        ("100% honey", "stop printing “100%”"),
        ("No added sugar", "no sugar of any type was added"),
        ("No preservatives", "only if the additive is in none"),
    ],
)
def test_the_law_is_explained(front, words):
    assert words in check(GRANOLA, front).rule.text


def test_not_every_claim_has_a_law():
    assert check(GRANOLA, "No maida").rule is None


def test_the_most_surprising_claims_come_first():
    front = ["No preservatives", "Oats", "With honey", "No added sugar"]

    results = check_all(GRANOLA, *front)

    topics = [result.topic for result in results]
    assert topics == ["added sugar", "honey", "preservatives", "oats"]


def test_one_food_is_not_checked_twice():
    label = "Water, sugar, mango pulp (10%), orange juice (2%)"

    mango = check_all(label, "Fruit drink", "Real mango")
    both = check_all("Water, sugar, orange juice", "Fruit drink", "Orange")

    assert [result.topic for result in mango] == ["mango", "fruit"]
    assert [result.topic for result in both] == ["orange"]


def test_a_front_without_claims():
    assert check_all(GRANOLA, "Crunchy breakfast", "Net quantity 500 g") == []
