import pytest

from app.pipeline.layout import group_lines
from app.pipeline.ocr import OcrLine


def make_line(text: str, left: int, top: int, width: int, height: int = 40) -> OcrLine:
    right, bottom = left + width, top + height
    box = [(left, top), (right, top), (right, bottom), (left, bottom)]
    return OcrLine(text=text, confidence=1, box=box)


def test_lines_under_each_other_are_one_text():
    lines = [make_line("NO ADDED", 0, 0, 200), make_line("SUGAR", 40, 50, 120)]

    assert group_lines(lines) == ["NO ADDED\nSUGAR"]


def test_two_badges_side_by_side_stay_apart():
    # A photo is read row by row, so the lines of two badges are mixed.
    lines = [
        make_line("NO", 50, 0, 60),
        make_line("NO ADDED", 400, 0, 200),
        make_line("MAIDA", 0, 50, 160),
        make_line("SUGAR", 440, 50, 120),
    ]

    assert group_lines(lines) == ["NO\nMAIDA", "NO ADDED\nSUGAR"]


def test_words_in_one_row_are_read_from_left_to_right():
    lines = [make_line("MAIDA", 90, 20, 160), make_line("0%", 0, 0, 70, height=80)]

    assert group_lines(lines) == ["0% MAIDA"]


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
    assert len(group_lines([make_line("CRUNCHY OATS", 0, 0, 200), other])) == 2


def test_a_line_between_two_others_joins_them():
    lines = [
        make_line("MADE", 0, 0, 100),
        make_line("HONEY", 0, 100, 130),
        make_line("WITH REAL", 0, 50, 180),
    ]

    assert group_lines(lines) == ["MADE\nWITH REAL\nHONEY"]


def test_no_lines_give_no_texts():
    assert group_lines([]) == []
