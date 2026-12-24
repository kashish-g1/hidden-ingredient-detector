import pytest

from app.pipeline.normalize import normalize_name


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Invert SUGAR Syrup", "invert sugar syrup"),
        ("  liquid \n glucose ", "liquid glucose"),
        ("jaggery*", "jaggery"),
        ("glucose-fructose syrup", "glucose fructose syrup"),
        ("Refiner’s syrup", "refiners syrup"),
        ("dex-\ntrose", "dextrose"),
        ("gluc0se", "glucose"),
        ("g1ucose", "glucose"),
        ("ｓｕｇａｒ", "sugar"),
        ("INS 100", "ins 100"),
        ("Vitamin B12", "vitamin b12"),
        ("***", ""),
    ],
    ids=[
        "capital letters",
        "extra spaces",
        "footnote star",
        "hyphen inside a name",
        "apostrophe",
        "word split across lines",
        "zero read instead of o",
        "one read instead of l",
        "full-width letters",
        "additive code keeps its digits",
        "vitamin keeps its digits",
        "only punctuation",
    ],
)
def test_normalize_name(name, expected):
    assert normalize_name(name) == expected


def test_normalizing_twice_changes_nothing():
    once = normalize_name("Gluc0se-Fructose Syrup*")

    assert normalize_name(once) == once
