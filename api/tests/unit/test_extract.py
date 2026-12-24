import pytest

from app.pipeline.extract import extract_ingredient_text, is_table_cell
from app.pipeline.layout import Row
from tests.helpers import make_line, make_rows


def extract(*texts: str):
    return extract_ingredient_text(make_rows(*texts))


def test_only_the_ingredient_list_is_kept():
    result = extract(
        "Tasty Biscuits",
        "INGREDIENTS: Wheat Flour, Sugar,",
        "Liquid Glucose, Salt.",
        "NUTRITION INFORMATION per 100 g",
        "Total Sugars 25 g",
    )

    assert result.heading_found is True
    assert result.text == "Wheat Flour, Sugar,\nLiquid Glucose, Salt."


@pytest.mark.parametrize(
    "heading",
    [
        "Ingredients:",
        "lngredients:",
        "INGREDIENT :",
        "Ingredlents",
        "Ingredients-",
        "REDIENTS:",
    ],
)
def test_heading_is_found_despite_reading_mistakes(heading):
    result = extract(f"{heading} oats, honey")

    assert result.heading_found is True
    assert result.text == "oats, honey"


@pytest.mark.parametrize(
    "ending",
    [
        "Nutritional Information",
        "Allergen advice: see bold",
        "CONTAINS WHEAT AND SOY",
        "CONTAINS OATS, BARLEY AND MILK",
        "Contains: Hazelnuts",
        "Contains no milk",
        "May contain nuts",
        "Made in a factory that also handles nuts",
        "Manufactured & Packed by: Example Foods",
        "Net Wt 100 g",
        "Best before 6 months",
        "Store in a cool place",
        "Use by date: see front",
        "Storage conditions: keep in a cool and dry place",
        "For queries, contact us with the batch number",
        "Consumer care cell",
        "Batch no. 12",
        "Lic. No. 10012022000000",
        "Number of serves per pack: 10",
        "(Numbers in brackets as per International Numbering System)",
        "(INS - International Numbering System)",
        "PROPRIETARY FOOD",
        "fssai Lic. No. 10012022000000",
    ],
)
def test_list_stops_at_the_next_section(ending):
    assert extract("Ingredients: oats, sugar", ending).text == "oats, sugar"


@pytest.mark.parametrize(
    "ingredients",
    [
        "oats, contains 2% or less of: salt, sugar",
        "chocolate (contains milk, sugar), salt",
        "chocolate (cocoa, sugar, may contain nuts), honey",
        "nutritional yeast, sugar",
    ],
)
def test_list_is_not_cut_short(ingredients):
    assert extract(f"Ingredients: {ingredients}").text == ingredients


def test_heading_with_a_colon_is_preferred():
    result = extract("No artificial ingredients", "Ingredients: oats, honey")

    assert result.text == "oats, honey"


@pytest.mark.parametrize("texts", [("oats, sugar",), ("oats, sugar", "Ingredients:"), ()])
def test_all_text_is_kept_when_no_list_is_found(texts):
    result = extract(*texts)

    assert result.heading_found is False
    assert result.text == "\n".join(texts)


def test_the_rest_of_the_label_is_kept_apart():
    result = extract("Oat bar", "Ingredients: oats, honey. May contain nuts.", "50 g")

    assert result.text == "oats, honey."
    assert result.rest.split("\n") == [
        "Oat bar",
        "Ingredients: ",
        "May contain nuts.",
        "50 g",
    ]


def test_a_warning_is_kept_apart_without_a_heading():
    result = extract("oats, honey", "May contain nuts")

    assert result.heading_found is False
    assert result.text == "oats, honey"
    assert result.rest == "May contain nuts"


def test_unclear_lines_are_counted_only_inside_the_list():
    scores = [
        ("Blurry logo", 0.6),
        ("Ingredients:", 1),
        ("#!", 0.3),
        ("Flour, suger,", 0.7),
        ("salt", 1),
        ("%?", 0.4),
        ("Nutrition Information", 0.7),
        ("Energy", 0.6),
    ]

    lines = [
        make_line(text, top=50 * number, confidence=score)
        for number, (text, score) in enumerate(scores)
    ]

    result = extract_ingredient_text([Row([line]) for line in lines])

    assert result.text == "Flour, suger,\nsalt"
    assert result.unclear_lines == 3


def test_a_row_that_was_cut_in_two_is_unclear():
    # A reflection hides the end of "glucose". The rest of that row was read as
    # another column.
    rows = [
        Row([make_line("Ingredients: flour, palm oil,", top=0)]),
        Row([make_line("liquid glu", top=50, width=150)]),
        Row([make_line("milk solids, salt.", top=100)]),
        Row([make_line("Best before: see front", top=150)]),
        Row([make_line("maltodextrin,", left=250, top=50, width=150)]),
    ]

    assert extract_ingredient_text(rows).unclear_lines == 1


def test_text_next_to_the_list_or_the_heading_does_no_harm():
    rows = [
        Row([make_line("INGREDIENTS", top=0, width=150)]),
        Row([make_line("Flour, palm oil, sugar,", top=50)]),
        Row([make_line("milk solids, salt.", top=100)]),
        Row([make_line("Best before: see front", top=150)]),
        Row([make_line("New recipe!", left=250, top=0, width=150)]),
        Row([make_line("Packed in Pune", left=450, top=50, width=200)]),
    ]

    result = extract_ingredient_text(rows)

    assert result.text == "Flour, palm oil, sugar,\nmilk solids, salt."
    assert result.unclear_lines == 0


@pytest.mark.parametrize(
    "text",
    [
        "Energy (kcal)",
        "- Total Sugars (g) 10.6",
        "ADDED SUGARS 10.6 g",
        "Saturated Fat",
        "Dietary Fibre (g)",
        "10.6 g",
        "24%",
        "798.9",
        "Serving Size 30 g",
        "Per 100 g",
        "per serve",
        "% RDA*",
    ],
)
def test_cells_of_the_nutrition_table_are_recognised(text):
    assert is_table_cell(text)


@pytest.mark.parametrize(
    "text",
    [
        "sugar",
        "Sugar,",
        "(87%),",
        "milk protein,",
        "Edible vegetable fat",
        "Dark compound, no added sugar (12%)",
        "627, 631)",
        "Iron, Calcium",
        "salt",
        "added sugar",
        "added sugar,",
        "added sugars.",
        "iron,",
    ],
)
def test_ingredients_are_not_taken_for_table_cells(text):
    assert not is_table_cell(text)
