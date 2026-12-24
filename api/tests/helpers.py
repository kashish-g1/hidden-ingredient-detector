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


def make_rows(*texts: str) -> list[Row]:
    return [Row([line]) for line in make_paragraph(*texts)]
