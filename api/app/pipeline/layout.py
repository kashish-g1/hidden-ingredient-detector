"""Puts text back together that a designer has split over several lines."""

from typing import NamedTuple

from app.pipeline.ocr import OcrLine

MAX_GAP = 0.7  # Compared with the height of the smaller line.
MAX_SIZE_RATIO = 3


class Box(NamedTuple):
    left: float
    top: float
    right: float
    bottom: float

    @property
    def width(self) -> float:
        return self.right - self.left

    @property
    def height(self) -> float:
        return self.bottom - self.top


class PlacedLine(NamedTuple):
    text: str
    box: Box


def place(line: OcrLine) -> PlacedLine:
    xs, ys = zip(*line.box, strict=True)
    return PlacedLine(line.text, Box(min(xs), min(ys), max(xs), max(ys)))


def is_same_row(a: Box, b: Box) -> bool:
    shared = min(a.bottom, b.bottom) - max(a.top, b.top)
    return shared >= min(a.height, b.height) / 2


def is_same_column(a: Box, b: Box) -> bool:
    shared = min(a.right, b.right) - max(a.left, b.left)
    return shared >= min(a.width, b.width) / 2


def belong_together(a: Box, b: Box) -> bool:
    """Whether two lines are close to each other, and about the same size."""
    small, large = sorted((a.height, b.height))
    if large > small * MAX_SIZE_RATIO:
        return False
    if is_same_row(a, b):
        gap = max(a.left, b.left) - min(a.right, b.right)
    elif is_same_column(a, b):
        gap = max(a.top, b.top) - min(a.bottom, b.bottom)
    else:
        return False
    return gap <= small * MAX_GAP


def group_lines(lines: list[OcrLine]) -> list[str]:
    """Return every piece of text, such as one badge, with its own line breaks."""
    groups: list[list[PlacedLine]] = []
    for line in map(place, lines):
        near = [
            group
            for group in groups
            if any(belong_together(line.box, other.box) for other in group)
        ]
        joined = [line, *(other for group in near for other in group)]
        groups = [group for group in groups if group not in near] + [joined]
    return [write_out(group) for group in groups]


def write_out(group: list[PlacedLine]) -> str:
    """Join lines in reading order: top to bottom, and left to right."""
    rows: list[list[PlacedLine]] = []
    for line in sorted(group, key=lambda line: line.box.top):
        if rows and is_same_row(rows[-1][0].box, line.box):
            rows[-1].append(line)
        else:
            rows.append([line])
    return "\n".join(
        " ".join(line.text for line in sorted(row, key=lambda line: line.box.left))
        for row in rows
    )
