import pytest

from app.dictionary import Category, SugarEntry
from app.pipeline.analyze import summarize
from app.pipeline.detect import MatchMethod, SugarMatch


def make_match(
    name: str,
    position: int,
    method: MatchMethod = MatchMethod.EXACT,
    category: Category = Category.ADDED_SUGAR,
) -> SugarMatch:
    return SugarMatch(
        label_text=name,
        position=position,
        inside=None,
        method=method,
        sugar=SugarEntry(
            name=name, category=category, reason="Test reason", source="Test source"
        ),
    )


def test_different_sugars_are_counted():
    summary = summarize([make_match("sugar", 2), make_match("dextrose", 7)])

    assert summary.sugars == ["sugar", "dextrose"]
    assert summary.first_position == 2
    assert summary.message == (
        "2 different sugars found. The first is ingredient number 2."
    )


def test_same_sugar_twice_is_counted_once():
    summary = summarize([make_match("sugar", 2), make_match("sugar", 5)])

    assert summary.sugars == ["sugar"]
    assert summary.message.startswith("1 sugar found.")


def test_fuzzy_match_is_only_possible():
    summary = summarize(
        [make_match("sugar", 2), make_match("dextrose", 4, method=MatchMethod.FUZZY)]
    )

    assert summary.sugars == ["sugar"]
    assert summary.possible_sugars == ["dextrose"]
    assert summary.message.startswith("1 sugar found, plus 1 possible.")


def test_sugar_found_both_ways_is_not_also_possible():
    summary = summarize(
        [make_match("sugar", 2, method=MatchMethod.FUZZY), make_match("sugar", 5)]
    )

    assert summary.sugars == ["sugar"]
    assert summary.possible_sugars == []


def test_ambiguous_ingredient_is_not_called_a_sugar():
    summary = summarize([make_match("maltodextrin", 1, category=Category.AMBIGUOUS)])

    assert summary.sugars == []
    assert summary.first_position is None
    assert summary.worth_checking == ["maltodextrin"]
    assert summary.message.endswith("Also worth checking: maltodextrin.")


def test_no_matches_never_claims_sugar_free():
    summary = summarize([])

    assert summary.first_position is None
    assert summary.in_first_three is False
    assert "does not mean the product is sugar-free" in summary.message


@pytest.mark.parametrize(("position", "expected"), [(1, True), (3, True), (4, False)])
def test_in_first_three(position, expected):
    assert summarize([make_match("sugar", position)]).in_first_three is expected