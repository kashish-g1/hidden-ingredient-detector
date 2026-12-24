"""Puts pieces of text back together, in the order in which people read them.

The reader finds pieces of lines, anywhere in the photo. Here we find out which
pieces continue each other in one row, and which rows belong together, such as
the rows of a badge or of an ingredient list.
"""

from collections.abc import Callable
from functools import partial

import numpy as np

from app.pipeline.ocr import CLEAR_CONFIDENCE, OcrLine

MIN_CONFIDENCE = 0.5  # Below this, the text is mostly nonsense.

# All distances are compared with the height of the smaller text.
MAX_GAP_IN_ROW = 1
MAX_RATIO_IN_ROW = 2
BADGE_GAP = 0.7  # Between two rows. Two badges can be close to each other.
LIST_GAP = 2  # Then a list goes on after a row that we couldn't find.
MAX_RATIO_BELOW = 3
MAX_SHIFT = 1


class Row:
    """Pieces of text that continue each other, from left to right."""

    def __init__(self, pieces: list[OcrLine]) -> None:
        self.text = " ".join(
            piece.text for piece in pieces if piece.confidence >= MIN_CONFIDENCE
        )
        self.is_clear = all(piece.confidence >= CLEAR_CONFIDENCE for piece in pieces)
        points = sorted(point for piece in pieces for point in piece.path)
        self.xs, self.ys = np.transpose(points)
        self.left, self.right = float(self.xs[0]), float(self.xs[-1])
        self.middle = (self.left + self.right) / 2
        self.height = max(piece.height for piece in pieces)
        self.top = float(self.ys.min())

    def is_aligned_with(self, other: "Row") -> bool:
        """Whether both rows start at the same place, have the same middle, or
        are both long and mostly above each other."""
        shift = min(self.height, other.height) * MAX_SHIFT
        shared = min(self.right, other.right) - max(self.left, other.left)
        longest = max(self.right - self.left, other.right - other.left)
        return (
            abs(self.left - other.left) <= shift
            or abs(self.middle - other.middle) <= shift
            or shared >= longest / 2
        )


def chain[Item](
    items: list[Item], measure: Callable[[Item, Item], float | None]
) -> list[list[Item]]:
    """Link every item to the one that follows it, the closest pairs first.

    The measure returns the distance from one item to another, or None if that
    one can't follow it.
    """
    pairs = sorted(
        (distance, i, j)
        for i, item in enumerate(items)
        for j, other in enumerate(items)
        if i != j and (distance := measure(item, other)) is not None
    )
    chains = {number: [number] for number in range(len(items))}  # By their start.
    for _, i, j in pairs:
        start = next((s for s, links in chains.items() if links[-1] == i), None)
        if start is not None and j in chains and j != start:
            chains[start] += chains.pop(j)
    return [[items[number] for number in links] for links in chains.values()]


def measure_gap_after(piece: OcrLine, other: OcrLine) -> float | None:
    """How far the other piece is to the right, if it continues this one."""
    small, large = sorted((piece.height, other.height))
    (end_x, end_y), (start_x, start_y) = piece.path[-1], other.path[0]
    gap = (start_x - end_x) / small
    if (
        large > small * MAX_RATIO_IN_ROW
        or abs(start_y - end_y) > small / 2
        or not -1 <= gap <= MAX_GAP_IN_ROW
        or other.path[-1][0] <= end_x
    ):
        return None
    return abs(gap)


def measure_gap_below(max_gap: float, row: Row, other: Row) -> float | None:
    """How far the other row is below this one, if it is the next one."""
    small, large = sorted((row.height, other.height))
    left, right = max(row.left, other.left), min(row.right, other.right)
    if left >= right or large > small * MAX_RATIO_BELOW or not row.is_aligned_with(other):
        return None
    middle = (left + right) / 2
    distance = np.interp(middle, other.xs, other.ys) - np.interp(middle, row.xs, row.ys)
    gap = float(distance) - (row.height + other.height) / 2
    if distance < small / 2 or gap > small * max_gap:
        return None
    return gap


def turn_upright(lines: list[OcrLine]) -> list[OcrLine]:
    """Turn all positions, so that most of the text runs from left to right."""
    total = 0j
    for line in lines:
        (start_x, start_y), (end_x, end_y) = line.path[0], line.path[-1]
        total += complex(end_x - start_x, end_y - start_y)
    turn = total.conjugate() / abs(total) if total else 1
    upright = []
    for line in lines:
        points = [complex(x, y) * turn for x, y in line.path]
        path = [(point.real, point.imag) for point in points]
        upright.append(line.model_copy(update={"path": path}))
    return upright


def arrange(lines: list[OcrLine], max_gap: float) -> list[list[Row]]:
    """Return blocks of rows that belong together, from top to bottom."""
    rows = [Row(row) for row in chain(turn_upright(lines), measure_gap_after)]
    blocks = chain(rows, partial(measure_gap_below, max_gap))
    return sorted(blocks, key=lambda block: block[0].top)
