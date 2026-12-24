import pytest

from app.pipeline.separate import parse_ingredients, split_ingredients


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Wheat flour, sugar, salt", ["Wheat flour", "sugar", "salt"]),
        ("sugar; salt.", ["sugar", "salt"]),
        ("oil (palm, soy), salt", ["oil (palm, soy)", "salt"]),
        ("filling [cream (milk, sugar), cocoa], salt", ["filling [cream (milk, sugar), cocoa]", "salt"]),
        ("sugar,, salt,", ["sugar", "salt"]),
        ("", []),
        ("flour (maida, sugar, salt", ["flour (maida", "sugar", "salt"]),
        ("flour maida), sugar, salt", ["flour maida)", "sugar", "salt"]),
    ],
    ids=[
        "commas",
        "semicolon and full stop",
        "comma inside brackets",
        "nested brackets",
        "extra commas",
        "empty text",
        "missing closing bracket",
        "missing opening bracket",
    ],
)
def test_split_ingredients(text, expected):
    assert split_ingredients(text) == expected


def test_biscuit_label_has_nine_ingredients():
    label = (
        "Wheat flour (maida), sugar, edible vegetable oil (palm), invert sugar syrup, "
        "liquid glucose, cocoa solids (4%), dextrose, emulsifier (INS 322), salt."
    )

    ingredients = split_ingredients(label)

    assert len(ingredients) == 9
    assert ingredients[1] == "sugar"
    assert ingredients[-1] == "salt"



def test_positions_follow_the_label_order():
    ingredients = parse_ingredients("flour (maida, atta), sugar, salt")

    assert [(i.position, i.name) for i in ingredients] == [
        (1, "flour"),
        (2, "sugar"),
        (3, "salt"),
    ]


def test_bracketed_items_become_children():
    [filling] = parse_ingredients("filling [cream (milk, sugar), cocoa]")

    assert [child.name for child in filling.children] == ["cream", "cocoa"]
    assert [child.name for child in filling.children[0].children] == ["milk", "sugar"]


@pytest.mark.parametrize(
    "text", ["cocoa solids (4.5%)", "cocoa solids 4.5%", "4.5 % cocoa solids"]
)
def test_percentage_is_kept_apart_from_the_name(text):
    [cocoa] = parse_ingredients(text)

    assert cocoa.name == "cocoa solids"
    assert cocoa.percent == 4.5
    assert cocoa.children == []


@pytest.mark.parametrize("text", ["Cocoa* 4.5%", "Cocoa 4.5%*", "†Cocoa (4.5%)"])
def test_footnote_marks_are_not_part_of_the_name(text):
    [cocoa] = parse_ingredients(text)

    assert cocoa.name == "Cocoa"


def test_child_percentage_does_not_become_the_parents():
    [chocolate] = parse_ingredients("chocolate (sugar 40%, cocoa)")

    assert chocolate.percent is None
    assert chocolate.children[0].percent == 40


def test_missing_bracket_does_not_crash():
    ingredients = parse_ingredients("flour (maida, sugar")

    assert [i.name for i in ingredients] == ["flour (maida", "sugar"]


@pytest.mark.parametrize("text", ["filling [(milk, sugar)]", "filling ((milk), sugar)"])
def test_items_in_double_brackets_are_kept(text):
    [filling] = parse_ingredients(text)

    assert [(c.position, c.name) for c in filling.children] == [(1, "milk"), (2, "sugar")]


@pytest.mark.parametrize(
    "text",
    [
        "Salt (INS 320)\nCONTAINS ADDED FLAVOURS (VANILLA)",
        "Salt (INS 320). Contains added flavours (vanilla)",
    ],
)
def test_a_sentence_after_the_list_is_not_part_of_the_last_ingredient(text):
    salt, flavours = parse_ingredients(text)

    assert [child.name for child in salt.children] == ["INS 320"]
    assert flavours.name.lower() == "contains added flavours"


def test_a_footnote_is_not_part_of_the_last_ingredient():
    label = "Potato, *Seasoning (sugar, salt).\n*As flavouring agent."

    potato, seasoning, footnote = parse_ingredients(label)

    assert seasoning.name == "Seasoning"
    assert [child.name for child in seasoning.children] == ["sugar", "salt"]
    assert footnote.name == "As flavouring agent"


def test_a_footnote_in_a_new_line_is_not_part_of_the_last_ingredient():
    text = "Seasoning* (salt),\nFlavour(s) (Natural Flavouring\nSubstances)\n*As flavouring agent"

    names = [ingredient.name for ingredient in parse_ingredients(text)]

    assert names == ["Seasoning", "Flavours", "As flavouring agent"]


def test_a_line_that_starts_with_a_mark_can_be_inside_an_ingredient():
    flour, oil, salt = parse_ingredients("Flour, Cold-pressed\n*sunflower oil, Salt")

    assert oil.raw == "Cold-pressed\n*sunflower oil"


def test_a_plural_in_brackets_is_not_an_ingredient():
    [flavours] = parse_ingredients("Flavour(s) (vanilla)")

    assert flavours.name == "Flavours"
    assert [child.name for child in flavours.children] == ["vanilla"]


def test_contains_in_the_middle_of_a_name_stays_there():
    [milk] = parse_ingredients("milk solids contains lactose")

    assert milk.name == "milk solids contains lactose"
