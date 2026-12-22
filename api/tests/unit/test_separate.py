import pytest

from app.pipeline.separate import split_ingredients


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