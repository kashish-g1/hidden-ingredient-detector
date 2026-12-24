"""Builds lines of text as the reader returns them."""

from app.pipeline.layout import Row
from app.pipeline.ocr import OcrLine


def make_line(
    text: str,
    left: float = 0,
    top: float = 0,
    width: float = 400,
    height: float = 40,
    confidence: float = 1,
) -> OcrLine:
    """A straight line of text. Its place is given in pixels."""
    middle = top + height / 2
    path = [(left, middle), (left + width, middle)]
    return OcrLine(text=text, confidence=confidence, path=path, height=height)


def make_paragraph(*texts: str, confidence: float = 1) -> list[OcrLine]:
    """Lines of text right under each other."""
    return [
        make_line(text, top=50 * number, confidence=confidence)
        for number, text in enumerate(texts)
    ]


def make_table(*rows: tuple[str, ...], lean: float = 0) -> list[OcrLine]:
    """Cells next to and under each other. Every cell is a line of its own.

    If the table leans, its right side is lower, or higher with a number below 0.
    """
    lines = []
    for number, cells in enumerate(rows):
        for column, text in enumerate(cells):
            left, width = 400 * column, 18 * len(text)
            middle = 50 * number + 20
            path = [(x, middle + lean * x) for x in (left, left + width)]
            lines.append(OcrLine(text=text, confidence=1, path=path, height=40))
    return lines


def make_rows(*texts: str) -> list[Row]:
    return [Row([line]) for line in make_paragraph(*texts)]
