"""Checks the tool that measures the accuracy, but not the accuracy itself."""

import pytest
from pydantic import ValidationError

from app.config import DICTIONARY_DIR
from app.measure import (
    Label,
    Part,
    check_label,
    describe_outcome,
    describe_total,
    find_differences,
)
from app.pipeline.allergens import Allergens
from app.pipeline.detect import build_detector
from app.pipeline.photo import PhotoError
from app.pipeline.run import PhotoScanResult, scan_text

LABEL = Label(
    code="890",
    product="Biscuits",
    part=Part.PRACTICE,
    photo="https://example.com/biscuits.jpg",
    text="Wheat Flour (60%), Sugar, Invert Syrup, Chocolate (Sugar, Cocoa)",
    sugars=["Sugar", "Invert Syrup", "Sugar"],
)


def test_the_same_names_have_no_differences():
    assert find_differences(["Sugar", "Honey"], ["Sugar", "Honey"]) == ([], [])


def test_small_reading_mistakes_are_allowed():
    assert find_differences(["Invert Syrup"], ["lnvert Syrup"]) == ([], [])


def test_the_app_can_name_the_whole_ingredient():
    expected, found = ["Sugar"], ["Sugar coated fennel"]

    assert find_differences(expected, found) == ([], [])


def test_every_place_counts():
    missed, wrong = find_differences(["Sugar", "Sugar"], ["Sugar", "Honey"])

    assert missed == ["Sugar"]
    assert wrong == ["Honey"]


def test_the_closest_names_belong_together():
    missed, wrong = find_differences(["Sugar", "Invert Sugar"], ["Invert Sugar"])

    assert missed == ["Sugar"]
    assert wrong == []


@pytest.mark.parametrize("sugars", [["Honey"], ["Invert Syrup", "Sugar", "Sugar"]])
def test_sugars_must_be_in_the_text_in_order(sugars):
    with pytest.raises(ValidationError, match="isn't in the text"):
        Label.model_validate(LABEL.model_dump() | {"sugars": sugars})


@pytest.fixture(scope="module")
def detector():
    return build_detector(DICTIONARY_DIR)


def read_as(text: str, detector) -> PhotoScanResult:
    """Pretend that the text reader read this on the photo."""
    result = scan_text(text, detector)
    return PhotoScanResult(
        **dict(result),
        allergens=Allergens(contains=[], may_contain=[]),
        nutrition=None,
        text=text,
        warnings=[],
    )


def test_a_perfect_reading_has_no_mistakes(detector):
    outcome = check_label(LABEL, lambda: read_as(LABEL.text, detector), detector)

    assert (outcome.missed, outcome.wrong) == ([], [])
    assert outcome.likeness == 100
    assert outcome.is_same_rating


def test_a_bad_reading_is_counted(detector):
    text = "Wheat Flour (60%), 5ug4r, Honey, Chocolate (Sugar, Cocoa)"

    outcome = check_label(LABEL, lambda: read_as(text, detector), detector)

    assert outcome.missed == ["Invert Syrup", "Sugar"]
    assert outcome.wrong == ["Honey"]
    assert "found 1 of 3 sugars (33%)" in describe_total("All", [outcome])
    assert "1 of 2 answers are right (50%)" in describe_total("All", [outcome])


def test_names_that_are_not_clear_never_count(detector):
    label = LABEL.model_copy(update={"sugars": ["Sugar"], "maybe": ["Invert Syrup"]})
    text = "Wheat Flour, Sugar, Invert Syrup"

    outcome = check_label(label, lambda: read_as(text, detector), detector)

    assert (outcome.missed, outcome.wrong) == ([], [])


def test_a_refused_photo_misses_everything(detector):
    def refuse():
        raise PhotoError("This photo is damaged.")

    outcome = check_label(LABEL, refuse, detector)

    assert outcome.missed == LABEL.sugars
    assert not outcome.is_sure
    assert "asks for a better photo" in describe_outcome(outcome)
