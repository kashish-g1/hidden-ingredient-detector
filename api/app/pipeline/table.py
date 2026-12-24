"""Finds out which number belongs to which name in a nutrition table.

In a photo the rows lean, and on a round packet they are curved. A number is often
closer to the next name than to its own. So we guess how the rows run, give every
number to a name, and use these pairs to make a better guess.
"""

import re
from collections.abc import Callable, Iterable
from typing import NamedTuple

import numpy as np

from app.pipeline.layout import Point
from app.pipeline.ocr import OcrLine

# Not "15." at the end of a line, because then the rest isn't in the photo.
NUMBER = re.compile(
    r"(?<![\w.,])(\d{1,3}(?:,\d{3})+|\d+(?:[.,]\d+)?)(?!\d|\.$)"
    r"\s*(k?cal|kj|mc?g|ug|ml|g|%)?",
    re.IGNORECASE,
)
# The reader takes the g of "100 g" for a 9, and "0 g" for "Og", "08" or "09".
HUNDRED = re.compile(
    r"(?<![\d.,])100'?\s*(?:g\w{0,4}|(m[l1i|]))(?=\W|$|serv|per)|per\s*100[89q]\b",
    re.IGNORECASE,
)
SERVING = re.compile(  # "Serving size: 30 g", or "1 serve = 11.9 g".
    r"(?:serv|size|portion|pack|per)\D{0,25}(\d+(?:[.,]\d+)?)\s*(?:g|(ml))",
    re.IGNORECASE,
)
LETTER_O = re.compile(r"(?<!\w)o(?=\s?(?:g|mg|mcg)\b)", re.IGNORECASE)
ZERO_GRAMS = re.compile(r"(?<![\w.,])0[89]\b")
WEIGHT = re.compile(r"\bnet\b|\bw(?:eigh)?t\b|\bmrp\b", re.IGNORECASE)
THOUSANDS = re.compile(r",(?=\d{3}(?!\d))")
IN_BRACKETS = re.compile(r"(?<=.)[(\[][^()\[\]]*[)\]]")
WORD = re.compile(r"[a-z]{3}", re.IGNORECASE)
MAX_DIGITS = 6  # Longer numbers are barcodes and licences.

# All distances are compared with the height of the text.
MAX_GAP_IN_NAME = 1.5
MAX_GAP_TO_WEIGHT = 8
MAX_DISTANCE = 0.6  # Further away, a number is in another row.
MAX_SHIFT = 1.8  # Between a number and the one above it in the same column.
PLACE_ERROR = 0.15  # How exactly we know where a piece of text is.
MAX_BEND = 0.1  # How much the direction of the rows usually changes.
ROUNDS = 8  # Until the guess doesn't get better any more.


class Piece(NamedTuple):
    """A name, a number, or a heading like "100 g", somewhere in the photo."""

    text: str
    unit: str
    left: Point
    right: Point
    height: float
    confidence: float
    line: int  # Pieces of the same line belong together.

    @property
    def x(self) -> float:
        return (self.left[0] + self.right[0]) / 2

    @property
    def y(self) -> float:
        return (self.left[1] + self.right[1]) / 2

    @property
    def value(self) -> float:
        return float(THOUSANDS.sub("", self.text).replace(",", "."))


class Pieces(NamedTuple):
    names: list[Piece]
    numbers: list[Piece]
    headings: list[Piece]
    servings: list[Piece]


def read_pieces(lines: Iterable[OcrLine], is_known: Callable[[str], bool]) -> Pieces:
    """Find the names, the numbers, the headings "100 g" and the servings."""
    pieces = Pieces([], [], [], [])
    for number, line in enumerate(lines):
        for everything, found in zip(pieces, split_line(line, number), strict=True):
            everything += found
    names = join_names(pieces.names, is_known)
    weights = [name for name in names if WEIGHT.search(name.text)]
    headings = [
        heading
        for heading in pieces.headings
        if not any(is_next_to(weight, heading) for weight in weights)
    ]
    return pieces._replace(names=names, headings=headings)


def is_next_to(name: Piece, number: Piece) -> bool:
    """Whether a number stands right after a name, such as "Net weight 100 g"."""
    height = min(name.height, number.height)
    gap = number.left[0] - name.right[0]
    shift = abs(number.left[1] - name.right[1])
    return -height < gap < height * MAX_GAP_TO_WEIGHT and shift < height / 2


def split_line(line: OcrLine, number: int) -> Pieces:
    """Cut a line into its names and numbers, such as "Protein 7.9 g"."""
    xs, ys = np.transpose(line.path)
    places = np.linspace(0, len(line.text), len(xs))

    def cut(start: int, end: int, text: str, unit: str | None = "") -> Piece:
        ends = np.interp([start, end], places, xs), np.interp([start, end], places, ys)
        left, right = map(tuple, np.transpose(ends).tolist())
        unit = (unit or "").lower()
        return Piece(text, unit, left, right, line.height, line.confidence, number)

    def blank(match: re.Match[str]) -> str:
        return " " * len(match.group())

    pieces = Pieces([], [], [], [])
    text = ZERO_GRAMS.sub("0g", LETTER_O.sub("0", line.text))
    for match in HUNDRED.finditer(text):
        unit = "ml" if match[1] else "g"
        pieces.headings.append(cut(*match.span(), text=match.group(), unit=unit))
    text = HUNDRED.sub(blank, text)
    for match in SERVING.finditer(text):
        pieces.servings.append(cut(*match.span(1), text=match[1], unit=match[2] or "g"))
    text = IN_BRACKETS.sub(blank, text)
    end = 0
    for match in [*NUMBER.finditer(text), None]:
        start = match.start() if match else len(text)
        words = text[end:start]
        if WORD.search(words):
            first = end + len(words) - len(words.lstrip())
            pieces.names.append(cut(first, end + len(words.rstrip()), words.strip()))
        if match:
            end = match.end()
            if len(match[1]) <= MAX_DIGITS:
                pieces.numbers.append(cut(start, end, text=match[1], unit=match[2]))
    return pieces


def join_names(names: list[Piece], is_known: Callable[[str], bool]) -> list[Piece]:
    """Put names back together that the reader found in pieces.

    The end of the ingredient list can be right next to a name in the table. We see
    that because the name makes sense on its own, but not together with the list.
    """
    joined: list[Piece] = []
    for name in sorted(names, key=lambda name: name.left[0]):
        for i, before in enumerate(joined):
            height = min(before.height, name.height)
            gap = name.left[0] - before.right[0]
            shift = abs(name.left[1] - before.right[1])
            is_next = -height < gap < height * MAX_GAP_IN_NAME and shift < height / 2
            text = f"{before.text} {name.text}"
            makes_sense = is_known(text) or not is_known(name.text)
            if is_next and name.line != before.line and makes_sense:
                joined[i] = before._replace(text=text, right=name.right, line=name.line)
                break
        else:
            joined.append(name)
    return joined


class Slope(NamedTuple):
    """How much a row leans at one place in the table."""

    x: float
    y: float
    slope: float
    error: float


def fit_slopes(samples: list[Slope]) -> np.ndarray:
    """Find a smooth change of the slope that fits most of the samples."""
    x, y, slope, error = np.transpose(samples)
    places = np.column_stack([np.ones(len(x)), y, x])
    # Without this, two or three samples could bend the rows as they like.
    usual = np.diag([0, 1 / MAX_BEND, 1 / MAX_BEND])
    keep = np.ones(len(x), dtype=bool)
    plane = np.zeros(3)
    for _ in range(ROUNDS):
        weights = keep / error
        plane, *_ = np.linalg.lstsq(
            np.vstack([places * weights[:, None], usual]),
            np.append(slope * weights, np.zeros(3)),
        )
        misses = np.abs(places @ plane - slope) / error
        keep = misses <= max(3, 2.5 * np.median(misses))
    return plane


class Table:
    """The names of the rows, and the numbers in each row, from left to right."""

    def __init__(self, names: list[Piece], numbers: list[Piece]) -> None:
        self.names = names
        points = np.array([(name.x, name.y) for name in names])
        self.middle = points.mean(axis=0)
        self.size = max(np.ptp(points[:, 1]), names[0].height)
        samples = [self.measure(name.left, name.right, name.height) for name in names]
        for _ in range(ROUNDS):
            self.slopes = fit_slopes(samples)
            self.rows = self.fill_rows(numbers)
            samples = [
                self.measure(names[i].right, (number.x, number.y), number.height)
                for i, row in enumerate(self.rows)
                for number in row
                if number.line != names[i].line
            ]
            if len(samples) < 3:
                break

    def measure(self, start: Point, end: Point, height: float) -> Slope:
        length = max(end[0] - start[0], 1)
        x, y = (np.add(start, end) / 2 - self.middle) / self.size
        slope = (end[1] - start[1]) / length
        return Slope(x, y, slope, PLACE_ERROR * height / length)

    def follow(self, name: Piece, x: float) -> float:
        """How high the row of a name is, further to the right."""
        start_x, start_y = name.right
        middle_x = ((start_x + x) / 2 - self.middle[0]) / self.size
        middle_y = (start_y - self.middle[1]) / self.size
        return start_y + (x - start_x) * float(self.slopes @ [1, middle_y, middle_x])

    def fill_rows(self, numbers: list[Piece]) -> list[list[Piece]]:
        rows: list[list[Piece]] = [[] for _ in self.names]
        for number in sorted(numbers, key=lambda number: number.x):
            row = self.find_row(number)
            if row is not None:
                rows[row].append(number)
        return rows

    def find_row(self, number: Piece) -> int | None:
        before = [(i, name) for i, name in enumerate(self.names) if name.x < number.x]
        same_line = [(i, name) for i, name in before if name.line == number.line]
        if same_line:
            return max(same_line, key=lambda pair: pair[1].x)[0]
        near = []
        for i, name in before:
            distance = abs(self.follow(name, number.x) - number.y)
            if distance < number.height * MAX_DISTANCE:
                near.append((distance, i, name))
        if not near:
            return None
        _, row, name = min(near)
        for _, i, other in near:
            if other.left[0] > name.right[0]:  # In the right half of a wide table.
                row, name = i, other
        return row

    def find_column(self, heading: Piece) -> list[list[Piece]]:
        """Walk down from a heading, from each number to the one below it.

        Return the numbers of each row that can be in this column, the best one first.
        """
        above = heading

        def measure_shift(number: Piece) -> float:
            """Compare left ends, middles and right ends: all are used in tables."""
            lean = float(self.slopes[0]) * (number.y - above.y)
            pairs = (number.left[0], above.left[0]), (number.right[0], above.right[0])
            shifts = [a - b + lean for a, b in (*pairs, (number.x, above.x))]
            return min(map(abs, shifts))

        column: list[list[Piece]] = [[] for _ in self.names]
        for i in sorted(range(len(self.names)), key=lambda i: self.names[i].y):
            below = [
                number
                for number in self.rows[i]
                if number.y > heading.y + MAX_DISTANCE * number.height
            ]
            near = [n for n in below if measure_shift(n) < n.height * MAX_SHIFT]
            if near:
                column[i] = sorted(near, key=measure_shift)
                above = column[i][0]
        return column
