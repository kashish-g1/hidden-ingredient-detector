import pytest

from app.dictionary import Category, GuardList, SugarDictionary, SugarEntry, combine
from app.import_off import build_import, names_under
from app.pipeline.detect import SugarDetector

TAXONOMY = """\
en: added sugar

< en: added sugar
en: sugar
fr: sucre

# a comment
< fr: sucre
en: coconut sugar

< en: added sugar
en: tapioca syrup, cassava syrup
vegan:en: yes

< en: added sugar
en: polydextrose

en: salt
"""


def make_dictionary(*names: str) -> SugarDictionary:
    return SugarDictionary(
        version="test",
        sugars=[
            SugarEntry(
                name=name,
                category=Category.ADDED_SUGAR,
                reason="Test reason",
                source="Test source",
            )
            for name in names
        ],
    )


def test_everything_below_the_root_is_found():
    assert names_under(TAXONOMY) == [
        ["sugar"],
        ["coconut sugar"],
        ["tapioca syrup", "cassava syrup"],
        ["polydextrose"],
    ]


def test_missing_root_is_reported():
    with pytest.raises(ValueError, match="was not found"):
        names_under("en: salt")


def test_only_names_we_would_miss_are_imported():
    detector = SugarDetector(make_dictionary("sugar"), GuardList(phrases=["sugar free"]))

    [entry] = build_import(TAXONOMY, detector, {"polydextrose"}, "test").sugars

    assert entry.name == "tapioca syrup"
    assert entry.synonyms == ["cassava syrup"]
    assert entry.category == Category.SYRUP


def test_our_own_entry_wins_over_an_imported_one():
    combined = combine(make_dictionary("sugar"), make_dictionary("Sugar", "melado"))

    assert [entry.name for entry in combined.sugars] == ["sugar", "melado"]