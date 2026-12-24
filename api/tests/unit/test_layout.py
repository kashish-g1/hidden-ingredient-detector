import math

import pytest

from app.pipeline.layout import BADGE_GAP, LIST_GAP, arrange
from app.pipeline.ocr import OcrLine
from tests.helpers import make_line, make_paragraph


def read(lines: list[OcrLine], max_gap: float = BADGE_GAP) -> list[str]:
    """Return the text of every block, with its line breaks."""
    return ["\n".join(row.text for row in block) for block in arrange(lines, max_gap)]


def turn(lines: list[OcrLine], degrees: float) -> list[OcrLine]:
    """Turn a whole label, as if someone held the phone at an angle."""
    cos, sin = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    return [
        line.model_copy(
            update={"path": [(x * cos - y * sin, x * sin + y * cos) for x, y in line.path]}
        )
        for line in lines
    ]


def test_lines_under_each_other_are_one_text():
    lines = [make_line("NO ADDED", 0, 0, 200), make_line("SUGAR", 40, 50, 120)]

    assert read(lines) == ["NO ADDED\nSUGAR"]


def test_two_badges_side_by_side_stay_apart():
    # The reader returns lines in any order, so those of two badges are mixed.
    lines = [
        make_line("NO", 50, 0, 60),
        make_line("NO ADDED", 400, 0, 200),
        make_line("MAIDA", 0, 50, 160),
        make_line("SUGAR", 440, 50, 120),
    ]

    assert read(lines) == ["NO\nMAIDA", "NO ADDED\nSUGAR"]


def test_words_in_one_row_are_read_from_left_to_right():
    lines = [make_line("MAIDA", 90, 20, 160), make_line("0%", 0, 0, 70, height=80)]

    assert read(lines) == ["0% MAIDA"]


@pytest.mark.parametrize(
    "other",
    [
        make_line("With honey", 0, 120, 200),
        make_line("With honey", 0, 170, 900, height=160),
        make_line("With honey", 300, 50, 200),
    ],
    ids=["far below", "much larger", "in another column"],
)
def test_other_lines_stay_apart(other):
    assert len(read([make_line("CRUNCHY OATS", 0, 0, 200), other])) == 2


def test_a_line_between_two_others_joins_them():
    lines = [
        make_line("MADE", 0, 0, 100),
        make_line("HONEY", 0, 100, 130),
        make_line("WITH REAL", 0, 50, 180),
    ]

    assert read(lines) == ["MADE\nWITH REAL\nHONEY"]


def test_no_lines_give_no_texts():
    assert read([]) == []


LIST = make_paragraph("Wheat flour, palm oil,", "sugar, cocoa solids,", "salt")
LIST_TEXT = "Wheat flour, palm oil,\nsugar, cocoa solids,\nsalt"


@pytest.mark.parametrize("degrees", [0, 8, -8, 90, 180, 270])
def test_a_label_can_be_photographed_at_any_angle(degrees):
    assert read(turn(LIST, degrees)[::-1]) == [LIST_TEXT]


def test_a_column_next_to_the_list_comes_later():
    column = [
        make_line("Marketed by", 460, 5, 200),
        make_line("Example Foods", 460, 55, 200),
    ]

    assert read(LIST + column) == [LIST_TEXT, "Marketed by\nExample Foods"]


def test_a_reflection_in_a_list_does_not_make_two_columns():
    left, right = make_line("sugar,", 0, 50, 120), make_line("solids,", 280, 50, 120)
    lines = [LIST[0], left, right, make_line("salt, milk solids", 0, 100, 400)]

    assert read(lines) == ["Wheat flour, palm oil,\nsugar, solids,\nsalt, milk solids"]


def test_a_reflection_can_hide_words_of_the_first_row():
    heading, flour = make_line("INGREDIENTS:", 0, 0, 130), make_line("flour,", 290, 0, 110)

    [[first, _]] = arrange([heading, flour, make_line("sugar, salt", 0, 50)], LIST_GAP)

    assert first.text == "INGREDIENTS: flour,"
    assert not first.is_clear


def test_a_stretched_line_stays_together():
    # The gaps of two such lines can be above each other, like those of two columns.
    lines = [
        make_line("Mustard Seed, Mint, Black", 0, 0),
        make_line("Cardamom,", 0, 50, 120),
        make_line("Acidity", 156, 50, 76),
        make_line("Regulator", 280, 50, 120),
        make_line("(INS 330),", 0, 100, 140),
        make_line("Flavour", 166, 100, 80),
        make_line("Enhancer", 280, 100, 120),
        make_line("(INS 635), Wheat Bran", 0, 150),
    ]

    [[_, stretched, _, _]] = arrange(lines, LIST_GAP)

    assert stretched.text == "Cardamom, Acidity Regulator"
    assert stretched.is_clear


def test_a_gap_that_is_wider_than_the_others_can_hide_a_word():
    lines = [
        make_line("Wheat flour, palm oil,", 0, 0),
        make_line("sugar,", 0, 50, 100),
        make_line("salt,", 110, 50, 80),
        make_line("milk", 340, 50, 60),
        make_line("solids, cocoa solids", 0, 100),
    ]

    [[_, row, _]] = arrange(lines, LIST_GAP)

    assert row.text == "sugar, salt, milk"
    assert not row.is_clear


def test_two_columns_between_long_lines_stay_apart():
    columns = [
        make_line(text, left, 50 * number, 150)
        for number, texts in enumerate(
            [("Milk", "Batch"), ("Wheat", "Date"), ("Oats", "Price"), ("Rye", "Code")],
            start=1,
        )
        for text, left in zip(texts, (0, 250), strict=True)
    ]
    lines = [make_line("A long line", 0, 0), *columns, make_line("Another one", 0, 250)]

    assert "Milk Batch" not in "\n".join(read(lines))


def test_a_column_beside_the_heading_stays_apart():
    # The row below runs across the gap, but the ones above stop there too.
    lines = [
        make_line("Coated wafer", 0, 0, 110),
        make_line("When laid flat, this", 200, 0, 200),
        make_line("INGREDIENTS", 0, 50, 130),
        make_line("covers a large area", 200, 50, 200),
        make_line("Sugar, milk solids, cocoa solids", 0, 100, 400),
    ]

    texts = read(lines)

    assert "Coated wafer\nINGREDIENTS\nSugar, milk solids, cocoa solids" in texts


def test_a_list_goes_on_after_a_missing_row():
    lines = [LIST[0], LIST[2]]

    assert read(lines, LIST_GAP) == ["Wheat flour, palm oil,\nsalt"]


def test_a_bent_row_stays_in_its_place():
    def bend(line: OcrLine) -> OcrLine:
        top = line.path[0][1]
        path = [(x, top + 60 * math.sin(x / 400 * math.pi)) for x in range(0, 401, 40)]
        return line.model_copy(update={"path": path})

    lines = [bend(LIST[0]), bend(LIST[1]), make_line("salt", 0, 107, 80)]

    assert read(lines) == [LIST_TEXT]


def test_unreadable_pieces_are_left_out_and_reported():
    lines = [make_line("sugar,", 0, 0, 120), make_line("#!", 130, 0, 60, confidence=0.3)]

    [[row]] = arrange(lines, LIST_GAP)

    assert row.text == "sugar,"
    assert not row.is_clear
