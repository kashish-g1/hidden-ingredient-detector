import pytest

from app.pipeline.ocr import OcrLine
from app.pipeline.table import Pieces, Table, read_pieces
from tests.helpers import make_line, make_paragraph, make_table


def is_known(text: str) -> bool:
    return text in ("Protein", "Sugars", "Total Sugars", "Fat", "Saturated Fat")


def read(*lines: OcrLine) -> dict[str, list[str]]:
    """Return the text of all pieces."""
    pieces = read_pieces(lines, is_known)
    return {
        kind: [f"{piece.text} {piece.unit}".strip() for piece in found]
        for kind, found in zip(Pieces._fields, pieces, strict=True)
    }


def read_rows(lines: list[OcrLine]) -> dict[str, list[str]]:
    pieces = read_pieces(lines, is_known)
    table = Table(pieces.names, pieces.numbers)
    return {
        name.text: [number.text for number in row]
        for name, row in zip(table.names, table.rows, strict=True)
    }


@pytest.mark.parametrize(
    ("text", "names", "numbers"),
    [
        ("Protein 7.9 g", ["Protein"], ["7.9 g"]),
        ("Energy (kcal) 389", ["Energy"], ["389"]),
        ("Energy: 1628kJ/389Kcal", ["Energy:"], ["1628 kj", "389 kcal"]),
        ("Fat 9g, Sugars 48g", ["Fat", ", Sugars"], ["9 g", "48 g"]),
        ("Zucker 2,4 g", ["Zucker"], ["2,4 g"]),
        ("Sodium 1,240 mg", ["Sodium"], ["1,240 mg"]),
        ("Added sugars Og", ["Added sugars"], ["0 g"]),
        ("Trans fat 09", ["Trans fat"], ["0 g"]),
        ("Protein 7.9 g (15%)", ["Protein"], ["7.9 g"]),
        ("Vitamin B12", ["Vitamin B12"], []),
        ("8901234567890", [], []),
        ("Added sugars 15.", ["Added sugars 15."], []),  # The photo ends there.
    ],
)
def test_cuts_a_line_into_names_and_numbers(text, names, numbers):
    found = read(make_line(text))

    assert (found["names"], found["numbers"]) == (names, numbers)
    assert found["headings"] == []


@pytest.mark.parametrize(
    ("text", "units"),
    [
        ("Per 100 g", ["g"]),
        ("PER 100ML", ["ml"]),
        ("Typical values per 100gm", ["g"]),
        ("Per 1009", ["g"]),
        ("100g9", ["g"]),
        ("Per 100 gserve", ["g"]),
        ("Per 100'ml (Approx.)", ["ml"]),
        ("PER 100mI", ["ml"]),
        ("100 mlPer Serve", ["ml"]),
        ("Per serving 30 g", []),
        ("Per 1100 g", []),
        ("Net weight 100 g", []),
    ],
)
def test_finds_the_heading(text, units):
    headings = read_pieces([make_line(text)], is_known).headings

    assert [heading.unit for heading in headings] == units


@pytest.mark.parametrize(
    ("text", "servings"),
    [
        ("1serve=11.9g.Pack contains 1 serve.", ["11.9 g"]),
        ("Serve Size: 200 ml; 2.5 servings in this pack", ["200 ml"]),
        ("Per 100 g Per 30 g", ["30 g"]),
        ("50 g added sugar, 2000 mg sodium per day", []),
    ],
)
def test_finds_the_size_of_a_serving(text, servings):
    assert read(make_line(text))["servings"] == servings


@pytest.mark.parametrize(
    ("first", "second"),
    [("Total", "Sugars"), ("Saturated", "Fat"), ("Dietary", "Fibre")],
)
def test_joins_a_name_that_was_read_in_two_pieces(first, second):
    lines = make_line(first, 0, 0, 90), make_line(second, 100, 0, 110)

    assert read(*lines)["names"] == [f"{first} {second}"]


def test_does_not_join_the_ingredient_list_to_a_name_in_the_table():
    lines = make_line("Cocoa", 0, 0, 90), make_line("Protein", 100, 0, 110)

    assert read(*lines)["names"] == ["Cocoa", "Protein"]


@pytest.mark.parametrize("lean", [-0.3, -0.1, 0, 0.1, 0.3])
def test_follows_rows_that_lean(lean):
    table = make_table(
        ("Energy", "81", "539"),
        ("Protein", "0.9", "6.3"),
        ("Carbohydrate", "8.6", "57.5"),
        ("Sugars", "8.4", "56.3"),
        ("Fat", "4.6", "30.9"),
        lean=lean,
    )

    assert read_rows(table) == {
        "Energy": ["81", "539"],
        "Protein": ["0.9", "6.3"],
        "Carbohydrate": ["8.6", "57.5"],
        "Sugars": ["8.4", "56.3"],
        "Fat": ["4.6", "30.9"],
    }


def test_a_wide_table_has_names_in_its_right_half_too():
    table = make_table(
        ("Energy", "539", "Sugars", "56.3"),
        ("Protein", "6.3", "Fat", "30.9"),
    )

    assert read_rows(table) == {
        "Energy": ["539"],
        "Protein": ["6.3"],
        "Sugars": ["56.3"],
        "Fat": ["30.9"],
    }


def test_a_number_far_from_every_row_belongs_to_none():
    rows = make_paragraph("Energy 539", "Protein 6.3")

    assert read_rows([*rows, make_line("7", 600, 400, 20)]) == {
        "Energy": ["539"],
        "Protein": ["6.3"],
    }


def test_a_column_is_found_even_if_a_number_is_missing():
    lines = make_table(
        ("Nutrition", "Serving", "100 g"),
        ("Energy", "81", "539"),
        ("Protein", "0.9", ""),
        ("Fat", "4.6", "30.9"),
    )
    pieces = read_pieces([line for line in lines if line.text], is_known)
    table = Table(pieces.names, pieces.numbers)

    column = table.find_column(pieces.headings[0])

    found = {
        name.text: row[0].text
        for name, row in zip(table.names, column, strict=True)
        if row
    }
    assert found == {"Energy": "539", "Fat": "30.9"}


def test_a_column_starts_below_its_heading():
    # The end of the next heading, "Per serve (11.9 g)", is a little lower.
    lines = [
        make_line("100 g", left=300, top=0, width=80),
        make_line("Serving 11.9 g", left=240, top=8, width=200),
        make_line("Protein", left=0, top=60, width=100),
        make_line("6.4", left=310, top=60, width=60),
        make_line("0.8", left=400, top=60, width=50),
        make_line("Fat", left=0, top=110, width=100),
        make_line("24.8", left=310, top=110, width=60),
        make_line("2.9", left=400, top=110, width=50),
    ]
    pieces = read_pieces(lines, is_known)
    table = Table(pieces.names, pieces.numbers)

    column = table.find_column(pieces.headings[0])

    assert [row[0].text for row in column if row] == ["6.4", "24.8"]
