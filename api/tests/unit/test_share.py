import random

import pytest

from app.pipeline.separate import parse_ingredients
from app.pipeline.share import add_shares, estimate_shares


def pair(share):
    return round(share.low, 1), round(share.high, 1)


def ranges(printed):
    return [pair(share) for share in estimate_shares(printed)]


def test_one_gap_is_whatever_the_others_leave():
    assert ranges([60, None, 10, 5]) == [(60, 60), (25, 25), (10, 10), (5, 5)]


def test_two_gaps_in_a_row_keep_their_order():
    # The two gaps add up to 40, and the first has at least as much as the second.
    assert ranges([50, None, None, 10])[1:3] == [(20, 30), (10, 20)]


def test_real_label_gives_a_range_for_sugar():
    # Oats, candied fruit, SUGAR, oat flour, oil, rice, and the rest of label1.
    printed = [25.1, 24, None, 10.7, None, 4.2, 3.9, 2.7, None, 1.8, None, None]
    printed += [0.6, 0.5, None, None, 0.1, None, None, None, None]

    assert ranges(printed)[2] == (10.7, 19.0)


@pytest.mark.parametrize(
    "printed",
    [
        [None, None],
        [10, None, 20],
        [60, None, 50],
        [30, None, None],
        [80, 40],
        [],
    ],
    ids=[
        "nothing printed",
        "not from most to least",
        "adds up to more than 100",
        "can't reach 100",
        "all printed, but far over 100",
        "no ingredients",
    ],
)
def test_no_estimate_when_the_numbers_cannot_tell(printed):
    assert estimate_shares(printed) is None


def test_rounded_percentages_are_used_as_printed():
    assert ranges([60.4, 30.2, 10]) == [(60.4, 60.4), (30.2, 30.2), (10, 10)]


def test_the_true_amount_is_always_inside_the_range():
    generator = random.Random(1)
    for _ in range(300):
        weights = [generator.random() ** 3 for _ in range(generator.randint(2, 12))]
        true = sorted((100 * w / sum(weights) for w in weights), reverse=True)
        printed = [amount if generator.random() < 0.4 else None for amount in true]

        for amount, share in zip(true, estimate_shares(printed) or [], strict=False):
            assert share.low - 0.01 <= amount <= share.high + 0.01


def test_things_in_brackets_share_what_the_brackets_belong_to():
    [creme, _] = add_shares(parse_ingredients("creme 30% (oil, sugar), flour (20%)"))

    assert [pair(child.share) for child in creme.children] == [(0, 30), (0, 15)]


@pytest.mark.parametrize(
    ("label", "expected"),
    [
        ("creme 30% (sugar 10%), flour 20%", (3, 10)),
        ("creme 30% (sugar 40%), flour 20%", (12, 12)),
    ],
    ids=["part of the packet or of the brackets", "only part of the brackets"],
)
def test_percentage_in_brackets_can_mean_two_things(label, expected):
    [creme, _] = add_shares(parse_ingredients(label))
    [sugar] = creme.children

    assert pair(sugar.share) == expected


def test_label_without_percentages_is_left_as_it_is():
    ingredients = parse_ingredients("water, sugar, salt")

    assert add_shares(ingredients) == ingredients
