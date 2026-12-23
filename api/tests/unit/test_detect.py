from app.dictionary import Category, SugarDictionary, SugarEntry
from app.pipeline.detect import build_index, detect_sugars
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


def detect(label: str):
    return detect_sugars(parse_ingredients(label), build_index(DICTIONARY))


def test_sugar_is_found_with_its_position():
    [match] = detect("flour (maida, atta), Sugar, salt")

    assert match.label_text == "Sugar"
    assert match.position == 2
    assert match.inside is None


def test_synonym_gives_the_standard_name():
    [match] = detect("flour, LIQUID GLUCOSE*")

    assert match.label_text == "LIQUID GLUCOSE*"
    assert match.sugar.name == "glucose syrup"
    assert match.sugar.category == Category.SYRUP


def test_sugar_hidden_in_brackets_is_found():
    [match] = detect("flour, chocolate 20% (cocoa, sugar)")

    assert match.position == 2
    assert match.inside == "chocolate"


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