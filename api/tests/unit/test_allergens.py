from pathlib import Path

import pytest

from app.dictionary import load_allergens
from app.pipeline.allergens import Allergens, build_allergen_finder
from app.pipeline.extract import extract_ingredient_text
from app.pipeline.separate import parse_ingredients
from tests.helpers import make_rows

DICTIONARY_DIR = Path(__file__).parents[3] / "dictionary"

finder = build_allergen_finder(DICTIONARY_DIR)
entries = load_allergens(DICTIONARY_DIR / "allergens.yaml").allergens


def find(ingredients: str, warning: str = "") -> Allergens:
    return finder.find(parse_ingredients(ingredients), warning)


def contains(ingredients: str, warning: str = "") -> list[str]:
    return [item.name for item in find(ingredients, warning).contains]


def may_contain(ingredients: str, warning: str = "") -> list[str]:
    return [item.name for item in find(ingredients, warning).may_contain]


@pytest.mark.parametrize(
    ("allergen", "name"),
    [(entry.name, name) for entry in entries for name in [entry.name, *entry.names]],
)
def test_every_name_in_the_file_is_found(allergen, name):
    assert allergen in contains(f"sugar, {name.upper()} powder")


@pytest.mark.parametrize(
    ("allergen", "name"),
    [(entry.name, name) for entry in entries for name in entry.maybe],
)
def test_doubtful_names_are_only_a_maybe(allergen, name):
    assert allergen in may_contain(name)
    assert allergen not in contains(name)


@pytest.mark.parametrize(
    ("allergen", "name"),
    [(entry.name, name) for entry in entries for name in entry.unless],
)
def test_lookalikes_are_not_the_allergen(allergen, name):
    assert allergen not in contains(name) + may_contain(name)


def test_the_places_are_named():
    result = find("Oats, Biscuit (Wheat Flour, Butter), Improver (INS 223)")

    assert [(item.name, item.found_in) for item in result.contains] == [
        ("gluten", ["Oats", "Biscuit (Wheat Flour)"]),
        ("milk", ["Biscuit (Butter)"]),
        ("sulphites", ["Improver (INS 223)"]),
    ]


@pytest.mark.parametrize(
    "code", ["INS 223", "INS-223", "INS223", "E223", "E 223", "223"]
)
def test_codes_can_be_written_in_many_ways(code):
    assert contains(f"flour improver ({code})") == ["sulphites"]


def test_an_amount_is_not_a_code():
    assert contains("caffeine 220 mg") == []


@pytest.mark.parametrize(
    "ingredients",
    ["Refined Soyabean Oil", "Edible Vegetable Oil (Palm, Soybean)", "Soya & Palm Oil"],
)
def test_refined_oil_is_only_a_maybe(ingredients):
    assert contains(ingredients) == []
    assert may_contain(ingredients) == ["soy"]


@pytest.mark.parametrize(
    ("ingredients", "allergen"),
    [
        ("Sesame Oil", "sesame"),
        ("Edible Vegetable Oil (Mustard)", "mustard"),
        ("Cod Liver Oil", "fish"),
        ("Almonds roasted in palm oil", "almonds"),
    ],
)
def test_some_oils_are_a_yes(ingredients, allergen):
    assert contains(ingredients) == [allergen]


@pytest.mark.parametrize(
    "ingredients",
    ["Butter flavour", "Added flavours (butter)", "Cream flavouring substances"],
)
def test_a_flavour_is_only_a_maybe(ingredients):
    assert contains(ingredients) == []
    assert may_contain(ingredients) == ["milk"]


def test_a_warning_in_brackets_is_only_a_maybe():
    result = find("Dark chocolate (cocoa mass, may contain nuts)")

    assert result.contains == []
    assert [item.name for item in result.may_contain] == ["milk", "nuts"]


def test_the_packets_own_warning_is_read():
    warning = "CONTAINS GLUTEN, ALMONDS.\nMAY CONTAIN TRACES OF SOY\nAND MILK."

    result = find("Sugar, Oats", warning)

    assert [(item.name, item.found_in) for item in result.contains] == [
        ("gluten", ["Oats"]),
        ("almonds", []),
    ]
    assert [item.name for item in result.may_contain] == ["milk", "soy"]


@pytest.mark.parametrize(
    "warning",
    [
        "Contains wheat, soy & milk",
        "ALLERGEN INFORMATION: WHEAT, SOY, MILK",
        "Allergen Information\nContains Wheat, Soy and Milk. Best before 6 months",
        "CONTAINS WHEAT. MILK. SOY. SERVE WITH FISH CURRY",  # Misread commas.
        "CONTAINS WHEAT SOY MILK",  # Lost commas.
        "Contains: Wheat, Soy, Milk and added flavours (almond)",
    ],
)
def test_warnings_can_be_written_in_many_ways(warning):
    assert contains("sugar", warning) == ["gluten", "milk", "soy"]


@pytest.mark.parametrize(
    "warning",
    [
        "May contain egg and mustard",
        "May y contain egg and mustard",  # Read in two pieces.
        "Contains traces of egg and mustard",
        "Made in a factory that handles products which contain egg and mustard.",
        "PACKED ON EQUIPMENT THAT ALSO PROCESSES EGG, MUSTARD",
        "Our factory also handles egg, mustard",
    ],
)
def test_traces_are_only_a_maybe(warning):
    assert contains("sugar", warning) == []
    assert may_contain("sugar", warning) == ["egg", "mustard"]


@pytest.mark.parametrize(
    "warning",
    [
        "Contains no milk",
        "Does not contain wheat, milk",
        "Contains added sugar. Free from milk and gluten.",
        "GLUTEN FREE. 100% VEG",
        "Serve with milk",
        "Contains permitted natural colour. Best when served with milk",
    ],
)
def test_other_text_is_not_a_warning(warning):
    result = find("sugar", warning)

    assert result.contains == result.may_contain == []


def test_nuts_are_named_only_once():
    assert contains("Badam, Mixed Nuts", "Contains Nut") == ["almonds"]
    assert contains("Sugar", "Contains nuts") == ["nuts"]
    assert contains("Sugar", "Contains peanuts, tree nuts") == ["peanuts", "tree nuts"]


def test_a_warning_about_other_nuts_is_kept():
    assert contains("Almonds, sugar", "May contain nuts") == ["almonds"]
    assert may_contain("Almonds, sugar", "May contain nuts") == ["other nuts"]
    assert may_contain("Sugar", "May contain nuts") == ["nuts"]
    assert may_contain("Sugar", "May contain cashew nuts") == ["cashews"]
    assert may_contain("Sugar", "May contain peanuts and tree nuts") == [
        "peanuts",
        "tree nuts",
    ]


def test_a_sure_allergen_is_not_a_maybe_too():
    result = find("Milk, chocolate", "May contain milk")

    assert [item.name for item in result.contains] == ["milk"]
    assert result.may_contain == []


@pytest.mark.parametrize("entry", entries, ids=lambda entry: entry.name)
def test_a_warning_never_becomes_part_of_the_list(entry):
    label = f"Ingredients: rice, sugar.\nCONTAINS {entry.name.upper()}."
    rows = make_rows(*label.split("\n"))

    assert extract_ingredient_text(rows).text == "rice, sugar."
