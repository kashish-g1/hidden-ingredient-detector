import random

import pytest

from app.dictionary import Category, GuardList, SugarDictionary, SugarEntry
from app.pipeline.analyze import rate_matches, rate_product, summarize
from app.pipeline.detect import MatchMethod, SugarDetector, SugarMatch
from app.pipeline.separate import parse_ingredients
from app.pipeline.share import add_shares


def make_match(
    name: str,
    position: int,
    method: MatchMethod = MatchMethod.EXACT,
    category: Category = Category.ADDED_SUGAR,
) -> SugarMatch:
    return SugarMatch(
        label_text=name,
        position=position,
        rank=position,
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
    assert "does not mean the product is sugar-free" in summary.message


DETECTOR = SugarDetector(
    SugarDictionary(
        version="test",
        sugars=[
            SugarEntry(name=name, category=category, reason="Test", source="Test")
            for name, category in [
                ("sugar", Category.ADDED_SUGAR),
                ("honey", Category.NATURAL_SUGAR),
                ("dextrose", Category.ADDED_SUGAR),
                ("maltodextrin", Category.AMBIGUOUS),
            ]
        ],
    ),
    GuardList(phrases=["sugar free"]),
)


def read(label: str):
    ingredients = add_shares(parse_ingredients(label))
    return DETECTOR.detect(ingredients), ingredients


def get_share(label: str) -> tuple[float, float]:
    share = rate_product(*read(label)).share
    return round(share.low, 1), round(share.high, 1)


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("oats, nuts, sugar, salt, oil, milk, cocoa, rice", "high"),
        ("oats, nuts, salt, sugar, oil, milk, cocoa, rice", "medium"),
        ("oats, nuts, salt, oil, milk, cocoa, rice, sugar", "low"),
        ("oats, nuts, salt, sugar, honey, dextrose, cocoa, rice", "high"),
        ("oats, fruit (figs, dates (sugar)), nuts, rice, oil, salt, milk, cocoa", "medium"),
        ("peanuts 98%, sugar, salt", "low"),
        ("oats 85%, sugar 7%, nuts 7%", "medium"),
        ("water 85%, sugar 7%, lemon 7%", "high"),
    ],
    ids=[
        "among the first three",
        "first half of the list",
        "second half of the list",
        "three sugars that would be first together",
        "deep inside the second ingredient",
        "second, but the amounts show there is little",
        "between the two limits",
        "the same amount in a drink",
    ],
)
def test_product_is_rated(label, expected):
    assert rate_product(*read(label)).concern == expected


@pytest.mark.parametrize("label", ["oats, salt", "maltodextrin, salt", ","])
def test_product_without_sugar_gets_no_rating(label):
    matches, ingredients = read(label)

    assert rate_product(matches, ingredients) is None
    assert rate_matches(matches, ingredients) == matches


def test_every_sugar_gets_its_own_rating():
    matches = rate_matches(*read("sugar 60%, maltodextrin 30%, cocoa 8%, honey 2%"))

    assert [(match.sugar.name, match.concern) for match in matches] == [
        ("sugar", "high"),
        ("maltodextrin", None),
        ("honey", "low"),
    ]


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("oats 60%, sugar 20%, honey 15%, salt 5%", (35, 35)),
        ("oats 60%, sugar, honey, salt 5%", (35, 35)),
        ("oats 60%, sugar, salt", (20, 40)),
        ("oats 60%, sugar flavoured nuts 40%", (0, 40)),
        ("oats 60%, creme 40% (sugar, honey, dextrose)", (0, 40)),
    ],
    ids=[
        "all printed",
        "only the rest is printed",
        "sugar is at least as much as salt",
        "part of an ingredient",
        "never more than the brackets hold",
    ],
)
def test_shares_are_added_up(label, expected):
    assert get_share(label) == expected


def test_no_share_without_percentages():
    assert rate_product(*read("oats, sugar, salt")).share is None


def test_the_true_amount_of_sugar_is_always_inside_the_range():
    generator = random.Random(1)
    checked = 0
    for _ in range(300):
        names = generator.choices(["sugar", "honey", "oats", "nuts", "salt"], k=6)
        weights = sorted((generator.random() ** 2 for _ in names), reverse=True)
        true = [100 * weight / sum(weights) for weight in weights]
        label = ", ".join(
            f"{name} {amount:.3f}%" if generator.random() < 0.4 else name
            for name, amount in zip(names, true, strict=True)
        )
        rating = rate_product(*read(label))
        if rating is None or rating.share is None:
            continue

        checked += 1
        sugar = sum(
            amount
            for name, amount in zip(names, true, strict=True)
            if name in ("sugar", "honey")
        )
        assert rating.share.low - 0.01 <= sugar <= rating.share.high + 0.01
    assert checked > 200
