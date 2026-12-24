import pytest

from app.pipeline.nutrition import Nutrient, Nutrition, find_nutrient, find_nutrition
from app.pipeline.ocr import OcrLine
from tests.helpers import make_line, make_paragraph, make_table

SPREAD = [
    ("Nutrition facts", "Per 100 g"),
    ("Energy", "539 kcal"),
    ("Protein", "6.3 g"),
    ("Carbohydrate", "57.5 g"),
    ("Total sugars", "56.3 g"),
    ("Added sugars", "49.8 g"),
    ("Total fat", "30.9 g"),
]


def change(rows: list[tuple[str, ...]], **cells: str) -> list[tuple[str, ...]]:
    """Give some rows another number. An underscore is a space in the name."""
    new = {name.replace("_", " "): number for name, number in cells.items()}
    return [(row[0], new.get(row[0], row[1])) for row in rows]


def test_reads_total_and_added_sugars():
    assert find_nutrition(make_table(*SPREAD)) == Nutrition(
        total_sugars=56.3, added_sugars=49.8, unit="g"
    )


@pytest.mark.parametrize("lean", [-0.2, -0.1, 0.1, 0.2])
def test_reads_a_table_that_leans(lean):
    # The numbers are up to two rows higher or lower than their names.
    nutrition = find_nutrition(make_table(*SPREAD, lean=lean))

    assert nutrition is not None
    assert (nutrition.total_sugars, nutrition.added_sugars) == (56.3, 49.8)


def test_takes_the_numbers_for_100_g():
    table = make_table(
        ("", "Per serving 15 g", "Per 100 g", "% RDA"),
        ("Energy", "81 kcal", "539 kcal", "4%"),
        ("Protein", "0.9 g", "6.3 g", "2%"),
        ("Carbohydrate", "8.6 g", "57.5 g", "3%"),
        ("of which sugars", "8.4 g", "56.3 g", "9%"),
        ("Fat", "4.6 g", "30.9 g", "7%"),
    )

    assert find_nutrition(table) == Nutrition(
        total_sugars=56.3, added_sugars=None, unit="g"
    )


def test_a_title_belongs_to_the_first_column():
    table = make_table(
        ("Nutrition per 100 g",),
        ("", "", "% RDA per serve"),
        ("Energy (kcal)", "539", "4"),
        ("Protein (g)", "6.3", "2"),
        ("Carbohydrate (g)", "57.5", "3"),
        ("Total sugars (g)", "56.3", "9"),
        ("Total fat (g)", "30.9", "7"),
    )

    nutrition = find_nutrition(table)
    assert nutrition is not None
    assert nutrition.total_sugars == 56.3


def test_reads_a_table_right_next_to_the_ingredient_list():
    table = make_table(
        ("Sugar, Milk solids,", "Values", "Per 100 g"),
        ("Vegetable fat, Maida,", "Energy (kcal)", "438"),
        ("Cocoa solids (4.5%),", "Protein (g)", "6.4"),
        ("Emulsifier (Lecithin),", "Carbohydrate (g)", "47.4"),
        ("Raising agent (500),", "Total Sugars (g)", "35.1"),
        ("Salt, Flour treatment", "Added Sugars (g)", "28.9"),
        ("agent (516), Flavours", "Total Fat (g)", "24.8"),
    )

    nutrition = find_nutrition(table)

    assert nutrition
    assert (nutrition.total_sugars, nutrition.added_sugars) == (35.1, 28.9)


def test_knows_that_a_drink_is_measured_in_ml():
    table = make_table(
        ("Nutrition", "Per 100 ml"),
        ("Energy (kcal)", "44"),
        ("Carbohydrate (g)", "11"),
        ("Total sugars (g)", "11"),
        ("Added sugars (g)", "11"),
        ("Protein (g)", "0"),
    )

    assert find_nutrition(table) == Nutrition(
        total_sugars=11, added_sugars=11, unit="ml"
    )


def test_reads_a_table_without_columns():
    lines = make_paragraph(
        "Nutritional information per 100 g (approx.): Energy 539 kcal,",
        "Protein 6.3 g, Carbohydrate 57.5 g, of which sugars 56.3 g,",
        "Added sugars 49.8 g, Fat 30.9 g, of which saturated fat 10.6 g",
    )

    assert find_nutrition(lines) == Nutrition(
        total_sugars=56.3, added_sugars=49.8, unit="g"
    )


def test_understands_energy_in_kilojoules():
    assert find_nutrition(make_table(*change(SPREAD, Energy="2252 kJ"))) is not None


@pytest.mark.parametrize("energy", ["190 kcal", "270 kcal", "290 kcal"])
def test_fibre_can_be_part_of_the_carbohydrate_or_not(energy):
    # A cereal with 40 g of fibre. Its energy depends on how fibre was counted.
    table = make_table(
        ("Nutrition", "Per 100 g"),
        ("Energy", energy),
        ("Protein", "10 g"),
        ("Carbohydrate", "50 g"),
        ("Sugars", "2 g"),
        ("Dietary fibre", "40 g"),
        ("Fat", "0 g"),
    )

    nutrition = find_nutrition(table)
    assert nutrition is not None
    assert nutrition.total_sugars == 2


@pytest.mark.parametrize(
    "misread",
    [
        {"Energy": "239 kcal"},
        {"Carbohydrate": "87.5 g"},
        {"Total_fat": "80.9 g"},
        {"Total_sugars": "66.3 g"},  # More than all carbohydrate.
        {"Total_sugars": "36.3 g"},  # Less than the added sugar.
    ],
)
def test_does_not_believe_numbers_that_contradict_each_other(misread):
    assert find_nutrition(make_table(*change(SPREAD, **misread))) is None


@pytest.mark.parametrize(
    "missing",
    ["Nutrition facts", "Energy", "Carbohydrate", "Total sugars", "Total fat"],
)
def test_needs_every_important_row(missing):
    rows = [row for row in SPREAD if row[0] != missing]

    assert find_nutrition(make_table(*rows)) is None


def test_a_table_without_fat_can_be_complete():
    # The other numbers explain all of the energy, so no row is missing.
    table = make_table(
        ("Nutrition", "Per 100 g"),
        ("Energy", "392 kcal"),
        ("Carbohydrate", "98 g"),
        ("Total sugars", "71 g"),
    )

    assert find_nutrition(table) is not None


def test_numbers_for_a_serving_are_not_enough():
    rows = [("Nutrition facts", "Per serving 15 g"), *SPREAD[1:]]

    assert find_nutrition(make_table(*rows)) is None


def test_reads_a_heading_whose_g_became_a_9():
    rows = [("Nutrition facts", "1009"), *SPREAD[1:]]

    assert find_nutrition(make_table(*rows)) is not None


def test_a_1009_in_the_table_is_not_a_heading():
    table = make_table(
        ("Nutrition facts", "Per serving 43 g"),
        ("Energy (kJ)", "1009"),
        ("Protein (g)", "2.8"),
        ("Carbohydrate (g)", "25.7"),
        ("Total sugars (g)", "25.0"),
        ("Total fat (g)", "13.9"),
    )

    assert find_nutrition(table) is None


def make_two_columns(title: str, order: int = 1) -> list[OcrLine]:
    """A chocolate bar, for 100 g and for one serving of 11.9 g."""
    return make_table(
        (title,),
        *(
            (name, *numbers[::order])
            for name, *numbers in [
                ("Energy (kcal)", "438", "52"),
                ("Protein (g)", "6.4", "0.8"),
                ("Carbohydrate (g)", "47.4", "5.6"),
                ("Total sugars (g)", "35.1", "4.2"),
                ("Added sugars (g)", "28.9", "3.4"),
                ("Total fat (g)", "24.8", "2.9"),
            ]
        ),
    )


@pytest.mark.parametrize("order", [1, -1])
def test_the_serving_size_tells_which_column_is_for_100_g(order):
    nutrition = find_nutrition(make_two_columns("1 serve = 11.9 g", order))

    assert nutrition is not None
    assert (nutrition.total_sugars, nutrition.added_sugars) == (35.1, 28.9)


@pytest.mark.parametrize("title", ["Nutrition facts", "1 serve = 15 g"])
def test_does_not_guess_which_column_is_for_100_g(title):
    assert find_nutrition(make_two_columns(title)) is None


def test_the_weight_of_the_packet_is_not_a_heading():
    rows = [("Net weight", "100 g"), *SPREAD[1:]]

    assert find_nutrition(make_table(*rows)) is None


def test_finds_the_second_table():
    # Some packets also have a table for another country, without "100 g".
    export = change(SPREAD, Energy="81 kcal", Total_sugars="8.4 g")
    table = make_table(("Nutrition facts", "Per serving 15 g"), *export[1:], *SPREAD)

    assert find_nutrition(table) == Nutrition(
        total_sugars=56.3, added_sugars=49.8, unit="g"
    )


def test_a_heading_does_not_count_for_the_table_below_it():
    # The first table is unreadable, and the second one is for a serving.
    first = change(SPREAD, Energy="?", Total_sugars="?")
    table = make_table(*first, ("Nutrition facts", "Per serving 15 g"), *SPREAD[1:])

    assert find_nutrition(table) is None


def test_does_not_guess_between_several_products():
    table = make_table(
        ("", "Mango, per 100 g", "Lemon, per 100 g"),
        ("Energy (kcal)", "539", "419"),
        ("Protein (g)", "6.3", "6.3"),
        ("Carbohydrate (g)", "57.5", "27.5"),
        ("Total sugars (g)", "56.3", "26.3"),
        ("Total fat (g)", "30.9", "30.9"),
    )

    assert find_nutrition(table) is None


def test_corrects_a_g_that_was_read_as_9_everywhere():
    table = make_table(
        ("Nutrition facts", "Per 1009"),
        ("Energy", "539 kcal"),
        ("Protein", "6.39"),
        ("Carbohydrate", "57.59"),
        ("Total sugars", "56.39"),
        ("Added sugars", "09"),
        ("Total fat", "30.99"),
    )

    assert find_nutrition(table) == Nutrition(
        total_sugars=56.3, added_sugars=0, unit="g"
    )


def test_does_not_guess_if_only_the_sugar_ends_with_a_9():
    # Is it 56.39, or 56.3 g?
    table = make_table(*change(SPREAD, Total_sugars="56.39"))

    assert find_nutrition(table) is None


@pytest.mark.parametrize("sugar", ["22", "22 g"])
def test_does_not_guess_if_the_sugar_can_have_lost_its_point(sugar):
    # All other numbers have one. Is it 2.2?
    rows = change(SPREAD, Total_sugars=sugar, Added_sugars="?")

    assert find_nutrition(make_table(*rows)) is None


def test_does_not_guess_if_the_sugar_was_hard_to_read():
    table = [
        line.model_copy(update={"confidence": 0.7}) if line.text == "56.3 g" else line
        for line in make_table(*SPREAD)
    ]

    assert find_nutrition(table) is None


def test_ignores_a_piece_of_a_number():
    # Only the 3 of 56.3 was found. It's a much smaller piece of text.
    table = [
        make_line("3", 450, 215, 15, height=15) if line.text == "56.3 g" else line
        for line in make_table(*SPREAD)
    ]

    assert find_nutrition(table) is None


def test_leaves_out_added_sugar_that_is_unsure():
    table = make_table(*change(SPREAD, Added_sugars="49.89"))

    assert find_nutrition(table) == Nutrition(
        total_sugars=56.3, added_sugars=None, unit="g"
    )


def test_ignores_what_was_hard_to_read():
    table = make_table(*SPREAD)
    unclear = [line.model_copy(update={"confidence": 0.3}) for line in table]

    assert find_nutrition(unclear) is None


@pytest.mark.parametrize("lines", [[], [make_line("Ingredients: sugar, salt")]])
def test_most_photos_have_no_table(lines: list[OcrLine]):
    assert find_nutrition(lines) is None


@pytest.mark.parametrize(
    ("text", "nutrient"),
    [
        ("Total Sugars (g)", Nutrient.TOTAL_SUGARS),
        ("of which sugars", Nutrient.TOTAL_SUGARS),
        ("- ofwhichsugar", Nutrient.TOTAL_SUGARS),
        ("davon Zucker / of which sugars / azúcares", Nutrient.TOTAL_SUGARS),
        ("Includes Added Sugars", Nutrient.ADDED_SUGARS),
        ("Adced Sugar", Nutrient.ADDED_SUGARS),
        ("CARBOHYDRATES", Nutrient.CARBOHYDRATE),
        ("Energy value (kcal)", Nutrient.ENERGY),
        ("Dietary Fiber", Nutrient.FIBRE),
        ("Fat, total", Nutrient.FAT),
        ("Nutrition information: Energy", Nutrient.ENERGY),
        ("Saturated fat", None),
        ("Trans Fat", None),
        ("Sugar syrup", None),
        ("Sodium", None),
        ("Serving size", None),
    ],
)
def test_recognises_names(text, nutrient):
    assert find_nutrient(text) == nutrient
