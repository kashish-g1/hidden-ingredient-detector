from pathlib import Path

import pytest

from app.dictionary import load_claims
from app.pipeline.front import ClaimFinder

DICTIONARY_DIR = Path(__file__).parents[3] / "dictionary"

finder = ClaimFinder(load_claims(DICTIONARY_DIR / "claims.yaml"))


def find(*texts: str) -> list[str]:
    """Return what the front claims, such as "honey" or "no maida"."""
    return [
        f"no {claim.topic}" if claim.is_left_out else claim.topic
        for claim in finder.find(list(texts))
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Made with real honey", ["honey"]),
        ("With the goodness of almonds & oats", ["almonds", "oats"]),
        ("100% ATTA", ["whole wheat"]),
        ("NO ADDED\nSUGAR", ["no added sugar"]),
        ("No sugar added", ["no added sugar"]),
        ("SUGAR-FREE", ["no sugar"]),
        ("Zero refined sugar", ["no refined sugar"]),
        ("0% Maida", ["no maida"]),
        ("100% maida free", ["no maida"]),
        ("Free from palm oil & maida", ["no palm oil", "no maida"]),
        ("No maida, palm oil or MSG", ["no maida", "no palm oil", "no MSG"]),
        ("Whole wheat, 0% maida", ["whole wheat", "no maida"]),
        ("NOMAIDA", ["no maida"]),
        ("NOADDED\nSUGAR", ["no added sugar"]),
        ("MADE WITHREAL HONEY", ["honey"]),
        ("SUGARFREE", ["no sugar"]),
        ("NO ADDED PRESERVA-\nTIVES", ["no preservatives"]),
    ],
)
def test_claims_are_found(text, expected):
    assert find(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Best before date",
        "Sugar 10 g",
        "20% less sugar",
        "Mango flavour",
        "Honey flavoured",
        "Contains palm oil",
        "No honey",
        "Crunchy and light",
        "",
    ],
)
def test_other_text_is_not_a_claim(text):
    assert find(text) == []


def test_a_no_ends_with_its_line():
    assert find("No maida\nNo palm oil\nOats") == ["no maida", "no palm oil", "oats"]
    assert find("No compromise. Real mango") == ["mango"]
    assert find("No artificial sweeteners. Sugar 5 g") == ["no artificial sweeteners"]


def test_number_one_is_not_a_no():
    [claim] = finder.find(["India's No. 1 honey"])

    assert claim.topic == "honey"
    assert claim.quote == "India's No.1 honey"


def test_letters_that_look_alike_are_the_same():
    assert find("NO MAlDA", "NO PALM OlL") == ["no maida", "no palm oil"]


def test_the_quote_that_says_the_most_is_kept():
    [claim] = finder.find(["HONEY", "Made with\nreal honey", "The taste of our honey"])

    assert claim.quote == "Made with real honey"


@pytest.mark.parametrize(
    ("text", "quote"),
    [
        ("NOMAIDA", "No maida"),
        ("NOADDED PRESERVATIVES", "No preservatives"),
        ("ZERO PALMOIL", "No palm oil"),
        ("SUGARFREE", "SUGARFREE"),
    ],
)
def test_a_quote_without_its_spaces_is_written_out(text, quote):
    [claim] = finder.find([text])

    assert claim.quote == quote


def test_one_line_is_quoted_only_once():
    claims = finder.find(["No maida, palm oil or MSG", "With almonds & cranberries"])

    assert [claim.quote for claim in claims] == [
        "No maida, palm oil or MSG",
        "No palm oil",
        "No MSG",
        "With almonds & cranberries",
        "cranberry",
    ]


def test_a_very_long_quote_is_shortened():
    [claim] = finder.find(["Our farmers wake up early to bring you honey from the hills"])

    assert claim.quote == "honey"
