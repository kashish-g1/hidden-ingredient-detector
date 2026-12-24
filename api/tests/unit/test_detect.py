import pytest

from app.dictionary import Category, GuardList, SugarDictionary, SugarEntry
from app.pipeline.detect import MatchMethod, SugarDetector, build_phrase_pattern
from app.pipeline.separate import parse_ingredients

DICTIONARY = SugarDictionary(
    version="test",
    sugars=[
        SugarEntry(
            name="sugar",
            synonyms=["sucrose"],
            category=Category.ADDED_SUGAR,
            reason="Test reason",
            source="Test source",
        ),
        SugarEntry(
            name="glucose syrup",
            synonyms=["liquid glucose"],
            category=Category.SYRUP,
            reason="Test reason",
            source="Test source",
        ),
    ],
)


GUARDS = GuardList(phrases=["sugar free", "no added sugar", "sugar snap", "sucralose"])
DETECTOR = SugarDetector(DICTIONARY, GUARDS)


def detect(label: str):
    return DETECTOR.detect(parse_ingredients(label))


def test_sugar_is_found_with_its_position():
    [match] = detect("flour (maida, atta), Sugar, salt")

    assert match.label_text == "Sugar"
    assert match.position == 2
    assert match.inside is None


def test_synonym_gives_the_standard_name():
    [match] = detect("flour, LIQUID GLUCOSE*")

    assert match.label_text == "LIQUID GLUCOSE"
    assert match.sugar.name == "glucose syrup"
    assert match.sugar.category == Category.SYRUP


def test_sugar_hidden_in_brackets_is_found():
    [match] = detect("flour, chocolate 20% (cocoa, sugar)")

    assert match.position == 2
    assert match.inside == "chocolate"


def test_rank_counts_the_place_in_brackets_too():
    [match] = detect("flour, oats, chocolate (cocoa, sugar)")

    assert (match.position, match.rank) == (3, 6)


def test_brackets_of_a_sugar_are_not_counted_again():
    [match] = detect("flour, sugar (sucrose, glucose syrup)")

    assert match.inside is None


def test_deeply_hidden_sugar_is_found():
    [match] = detect("filling [cream (milk, sucrose), cocoa]")

    assert match.position == 1
    assert match.inside == "cream"


def test_label_without_sugar_gives_no_matches():
    assert detect("oats, salt") == []


def test_similar_words_are_not_matched():
    assert detect("sugar snap peas, sugar free chocolate") == []


def test_empty_label_gives_no_matches():
    assert detect("") == []


@pytest.mark.parametrize(
    ("label", "expected_name"),
    [
        ("liquid glucose syrup", "glucose syrup"),
        ("organic sugar", "sugar"),
        ("dried glucose syrup powder", "glucose syrup"),
    ],
)
def test_known_name_inside_a_longer_name_is_found(label, expected_name):
    [match] = detect(label)

    assert match.sugar.name == expected_name
    assert match.method == MatchMethod.PHRASE


def test_whole_name_is_an_exact_match():
    [match] = detect("sugar")

    assert match.method == MatchMethod.EXACT


def test_two_sugars_in_one_ingredient_are_both_found():
    matches = detect("sugar and glucose syrup")

    assert [match.sugar.name for match in matches] == ["sugar", "glucose syrup"]


def test_guard_does_not_hide_a_real_sugar():
    [match] = detect("sugar free syrup with liquid glucose")

    assert match.sugar.name == "glucose syrup"


def test_longest_name_wins():
    pattern = build_phrase_pattern(["corn syrup", "corn syrup solids"])

    assert pattern.findall("dried corn syrup solids") == ["corn syrup solids"]


@pytest.mark.parametrize(
    ("label", "expected_name"),
    [
        ("sucrse", "sugar"),
        ("organic sugor", "sugar"),
        ("liquid glucosc", "glucose syrup"),
        ("glucose syrupp", "glucose syrup"),
    ],
    ids=["missing letter", "inside a longer name", "wrong letter", "extra letter"],
)
def test_one_typo_is_still_found(label, expected_name):
    [match] = detect(label)

    assert match.sugar.name == expected_name
    assert match.method == MatchMethod.FUZZY


def test_sucralose_is_not_mistaken_for_sucrose():
    assert detect("sucralose") == []


def test_short_names_are_never_fuzzy_matched():
    entry = DICTIONARY.sugars[0].model_copy(update={"synonyms": ["gur"]})
    detector = SugarDetector(SugarDictionary(version="test", sugars=[entry]), GUARDS)

    assert detector.detect(parse_ingredients("guar gum")) == []


def test_correct_and_misspelled_sugars_are_both_found():
    matches = detect("sugar and liquid glucosc")

    assert [match.method for match in matches] == [MatchMethod.PHRASE, MatchMethod.FUZZY]


def test_unknown_name_with_a_sugar_ending_is_worth_checking():
    [match] = detect("flour, D-Tagatose, cellulose")

    assert match.sugar.name == "tagatose"
    assert match.method == MatchMethod.ENDING
    assert not match.is_sugar


@pytest.mark.parametrize("label", ["flavours (sugar)", "natural colour (glucose syrup)"])
def test_sugar_in_a_colour_or_flavouring_is_too_little_to_count(label):
    assert detect(label) == []


def test_a_colour_after_the_brackets_does_not_hide_the_sugar_in_them():
    # The comma after the brackets was hard to read.
    [match] = detect("choco chips (cocoa, sugar) natural colours")

    assert match.label_text == "sugar"
    assert match.position == 1


def test_flavoured_food_is_still_checked():
    [match] = detect("honey flavoured coating (sugar, oil)")

    assert match.inside == "honey flavoured coating"
