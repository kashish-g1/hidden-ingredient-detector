"""Reads how much sugar there is from the nutrition table.

One misread digit would give a wrong answer that looks exact. Luckily the numbers
in a table depend on each other: the energy comes from the protein, the carbohydrate
and the fat. So we only believe a table if its numbers fit together.
"""

import math
import re
from enum import StrEnum
from statistics import median
from typing import Literal

from pydantic import BaseModel, computed_field
from rapidfuzz import fuzz

from app.pipeline.layout import MIN_CONFIDENCE, turn_upright
from app.pipeline.ocr import CLEAR_CONFIDENCE, OcrLine
from app.pipeline.rate import DRINK_LIMITS, FOOD_LIMITS, Concern, rate_percent
from app.pipeline.table import Piece, Pieces, Table, read_pieces

NO_TABLE = (
    "We couldn't find the nutrition table. Please photograph the part of the packet "
    "that lists energy, protein and sugars."
)
ONLY_FOR_SERVINGS = (
    "We couldn't find a column for 100 g or 100 ml. Some packets only print how much "
    "there is in one serving, and that is hard to compare."
)
UNCLEAR_TABLE = (
    "We couldn't read all the numbers in this table. Try a closer photo, taken "
    "straight on."
)


class Nutrient(StrEnum):
    ENERGY = "energy"
    PROTEIN = "protein"
    CARBOHYDRATE = "carbohydrate"
    TOTAL_SUGARS = "total sugars"
    ADDED_SUGARS = "added sugars"
    FAT = "fat"
    FIBRE = "fibre"


# Without spaces and the last s, because the reader often leaves them out.
NAMES = {
    "energy": Nutrient.ENERGY,
    "energyvalue": Nutrient.ENERGY,
    "energykcal": Nutrient.ENERGY,
    "totalenergy": Nutrient.ENERGY,
    "calorie": Nutrient.ENERGY,
    "totalcalorie": Nutrient.ENERGY,
    "protein": Nutrient.PROTEIN,
    "totalprotein": Nutrient.PROTEIN,
    "carbohydrate": Nutrient.CARBOHYDRATE,
    "totalcarbohydrate": Nutrient.CARBOHYDRATE,
    "carbohydratetotal": Nutrient.CARBOHYDRATE,
    "sugar": Nutrient.TOTAL_SUGARS,
    "totalsugar": Nutrient.TOTAL_SUGARS,
    "sugartotal": Nutrient.TOTAL_SUGARS,
    "addedsugar": Nutrient.ADDED_SUGARS,
    "sugaradded": Nutrient.ADDED_SUGARS,
    "includeaddedsugar": Nutrient.ADDED_SUGARS,
    "fat": Nutrient.FAT,
    "totalfat": Nutrient.FAT,
    "fattotal": Nutrient.FAT,
    "dietaryfibre": Nutrient.FIBRE,
    "totaldietaryfibre": Nutrient.FIBRE,
    "fibre": Nutrient.FIBRE,
}
OTHER_FAT = re.compile(r"\b(?:satur|unsatur|mono|poly|trans)\w*\W+fat", re.IGNORECASE)
MIN_LIKENESS = 80  # In percent.
FILLERS = re.compile(r"^.{0,2}o?fwhi?c?[hn]|s$")  # "of which", also misread.
UNIT_IN_NAME = re.compile(r"\s\W*\w?m?g\w?\W*$|\(.*")
END_OF_SENTENCE = re.compile(r"[:;,.]")

MIN_ROWS = 3
MIN_REPEATED = 4  # One or two names can come again in the same table, or in a text.

# All distances are compared with the height of the text.
MIN_HEIGHT = 0.6  # A smaller number is only a part of one, such as the 5 of 7.5.
MIN_GAP_ABOVE_HEADING = 2  # In a photo that leans, the heading can seem lower.
MAX_GAP_BELOW_HEADING = 6
MAX_GAP_BETWEEN_ROWS = 10
MAX_GAP_BELOW_TABLE = 6  # The rows below also help to see how the rows run.

KCAL_PER_GRAM = {Nutrient.PROTEIN: 4, Nutrient.CARBOHYDRATE: 4, Nutrient.FAT: 9}
KCAL_PER_GRAM_OF_FIBRE = 2
KJ_PER_KCAL = 4.184
MAX_ENERGY_ERROR = 0.08  # The energy fits this well on 93 of 100 Indian packets.
MIN_ENERGY_ERROR = 5  # In kcal, because small numbers are rounded more.
ROUNDING = 0.5

MAX_RATIO_ERROR = 0.04  # Between the numbers for 100 g and for one serving.
MIN_RATIO_ERROR = 0.1

# The numbers of a nutrient. The best one comes first.
Rows = dict[Nutrient, list[Piece]]
Known = list[tuple[Nutrient, Piece]]


class Nutrition(BaseModel):
    """What the packet prints about sugar, in grams."""

    total_sugars: float
    added_sugars: float | None  # None if the table doesn't say, or isn't clear.
    unit: Literal["g", "ml"]  # The numbers are for 100 of these.

    @computed_field
    @property
    def concern(self) -> Concern:
        limits = DRINK_LIMITS if self.unit == "ml" else FOOD_LIMITS
        return rate_percent(self.total_sugars, limits)


def find_nutrition(lines: list[OcrLine]) -> Nutrition | None:
    """Return the sugar in 100 g or 100 ml, if the numbers fit together."""
    pieces = find_pieces(lines)
    end = -math.inf
    for known in split_tables(find_known(pieces.names), pieces.headings):
        if len(known) >= MIN_ROWS:
            nutrition = read_table(known, pieces, end)
            if nutrition:
                return nutrition
            end = known[-1][1].y
    return None


def explain_failure(lines: list[OcrLine]) -> str:
    """Tell people what to do if we find no answer in their photo of a table."""
    pieces = find_pieces(lines)
    if len(find_known(pieces.names)) < MIN_ROWS:
        return NO_TABLE
    return UNCLEAR_TABLE if pieces.headings else ONLY_FOR_SERVINGS


def find_pieces(lines: list[OcrLine]) -> Pieces:
    clear = [line for line in lines if line.confidence >= MIN_CONFIDENCE]
    return read_pieces(turn_upright(clear), is_known)


def is_known(text: str) -> bool:
    """Whether this is a name in a nutrition table, also if we don't need its row."""
    return find_nutrient(text) is not None or OTHER_FAT.search(text) is not None


def find_nutrient(text: str) -> Nutrient | None:
    """Recognise the name of a row, also with a few wrong letters."""
    text = text.lower().replace("fiber", "fibre").replace("|", "l")
    last_words = END_OF_SENTENCE.split(text.rstrip(" :;,.-"))[-1]
    best, nutrient = 0.0, None
    for part in [*text.split("/"), last_words]:  # "Energy / Energie"
        letters = re.sub(r"[^a-z]", "", UNIT_IN_NAME.sub("", part.strip("()[] ")))
        letters = FILLERS.sub("", letters)
        likeness, name = max((fuzz.ratio(letters, name), name) for name in NAMES)
        if likeness > best:
            best, nutrient = likeness, NAMES[name]
    return nutrient if best >= MIN_LIKENESS else None


def find_known(names: list[Piece]) -> Known:
    """Return the names that we know, from top to bottom."""
    names = sorted(names, key=lambda name: name.y)
    known = [(find_nutrient(name.text), name) for name in names]
    return [(nutrient, name) for nutrient, name in known if nutrient]


def split_tables(known: Known, headings: list[Piece]) -> list[Known]:
    """Split between two tables. Some packets have one for India and one for export.

    Then there is a heading between two rows, or many names come again.
    """
    cuts = range(1, len(known))
    gaps = {i: known[i][1].y - known[i - 1][1].y for i in cuts}
    for i in cuts:
        above, below = known[i - 1][1], known[i][1]
        if gaps[i] > MAX_GAP_BETWEEN_ROWS * above.height or any(
            is_between(above, heading, below) for heading in headings
        ):
            return [known[:i], *split_tables(known[i:], headings)]

    names = [nutrient for nutrient, _ in known]
    repeated = {i: len(set(names[:i]) & set(names[i:])) for i in cuts}
    if max(repeated.values(), default=0) < MIN_REPEATED:
        return [known]
    cut = max(cuts, key=lambda i: (repeated[i], gaps[i]))
    return [known[:cut], *split_tables(known[cut:], headings)]


def is_between(above: Piece, heading: Piece, below: Piece) -> bool:
    """Whether a heading is clearly below one row, and above the next one."""
    return above.y + MIN_GAP_ABOVE_HEADING * above.height < heading.y < below.y


def read_table(known: Known, pieces: Pieces, end: float) -> Nutrition | None:
    """Read one table. The end is where the table above it stops."""
    places = [name for _, name in known]
    height = median(name.height for name in places)
    left, right = min(n.left[0] for n in places), max(n.right[0] for n in places)
    top, bottom = places[0].y - height, places[-1].y + MAX_GAP_BELOW_TABLE * height
    names = [
        name
        for name in pieces.names
        if name.left[0] <= right and name.right[0] >= left and top <= name.y <= bottom
    ]
    numbers = [
        number
        for number in pieces.numbers
        if number.unit != "%" and number.height > MIN_HEIGHT * height
    ]
    table = Table(names, numbers)

    headings = find_headings(pieces.headings, table, places[0], end)
    if not headings:
        misread = find_misread_headings(numbers, known, table)
        headings = find_headings(misread, table, places[0], end)
    if headings:
        answers = [read_column(known, table, heading) for heading in headings]
    else:
        answers = [
            read_rows(rows, serving.unit)
            for serving in pieces.servings
            for rows in compare_with_serving(known, table, serving)
        ]

    # A packet with several products has a column for each, and we don't know which
    # one is meant.
    found = [nutrition for nutrition in answers if nutrition]
    is_sure = len({nutrition.total_sugars for nutrition in found}) == 1
    return found[0] if is_sure else None


def find_headings(
    headings: list[Piece], table: Table, first: Piece, end: float
) -> list[Piece]:
    """Return every "100 g" in the row right above the table, the closest one first."""
    above = []
    for heading in headings:
        gap = (table.follow(first, heading.x) - heading.y) / first.height
        if heading.y > end and -1 < gap < MAX_GAP_BELOW_HEADING:
            above.append((gap, heading))
    above.sort()
    return [heading for gap, heading in above if gap < above[0][0] + 1]


def find_misread_headings(
    numbers: list[Piece], known: Known, table: Table
) -> list[Piece]:
    """Return every "1009" that isn't in one of the rows, because it means "100 g"."""
    rows = [table.rows[table.names.index(name)] for _, name in known]
    in_rows = {number for row in rows for number in row}
    return [n for n in numbers if n.text in ("1008", "1009") and n not in in_rows]


def read_column(known: Known, table: Table, heading: Piece) -> Nutrition | None:
    for rows in choose_numbers(known, table, heading):
        nutrition = read_rows(rows, heading.unit)
        if nutrition:
            return nutrition
    return None


def read_rows(rows: Rows, unit: str) -> Nutrition | None:
    rows = drop_misread_units(rows)
    if not fits_together(rows):
        return None
    return Nutrition(
        total_sugars=rows[Nutrient.TOTAL_SUGARS][0].value,
        added_sugars=read_added_sugars(rows),
        unit="ml" if unit == "ml" else "g",
    )


def choose_numbers(known: Known, table: Table, heading: Piece) -> list[Rows]:
    """Return what can be the numbers for 100 g, the most likely ones first.

    They are below the heading, if it is above a column. If it is in the title, such
    as "Nutrition information per 100 g", they are the first numbers in their rows.
    """
    column = table.find_column(heading)
    below: Rows = {}
    first: Rows = {}
    for nutrient, name in known:
        i = table.names.index(name)
        if column[i]:
            below.setdefault(nutrient, column[i])
        if table.rows[i]:
            first.setdefault(nutrient, table.rows[i])

    lines = [name.line for _, name in known]
    if len(lines) - len(set(lines)) >= 2:  # "Energy 64 kcal, Protein 6 g, ..."
        return [first]
    has_columns = sum(len(row) > 1 for row in first.values()) > len(first) / 3
    if len(below) >= max(2, len(first) / 2):
        return [below] if has_columns else [below, first]
    is_title = all(heading.x < row[0].x for row in first.values())
    return [first] if is_title or not has_columns else []


def compare_with_serving(known: Known, table: Table, serving: Piece) -> list[Rows]:
    """Find out which column is for 100 g without its heading.

    If one serving is 11.9 g, its numbers are 0.119 times the numbers for 100 g.
    """
    rows: Rows = {}
    for nutrient, name in known:
        row = table.rows[table.names.index(name)]
        if len(row) > 1:
            rows.setdefault(nutrient, row)
    swapped = {nutrient: [row[1], row[0], *row[2:]] for nutrient, row in rows.items()}
    ratio = serving.value / 100
    return [columns for columns in (rows, swapped) if has_ratio(columns, ratio)]


def has_ratio(rows: Rows, ratio: float) -> bool:
    """Whether the second number is the first one times this ratio, in most rows."""
    fitting = 0
    for first, second, *_ in rows.values():
        expected = first.value * ratio
        error = max(expected * MAX_RATIO_ERROR, MIN_RATIO_ERROR)
        # A tiny number is rounded so much that it proves nothing.
        if expected > error and abs(second.value - expected) <= error:
            fitting += 1
    return fitting >= max(MIN_ROWS, len(rows) / 2)


def drop_misread_units(rows: Rows) -> Rows:
    """Cut off the last digit of all numbers, if it was a g.

    The reader often takes the g of "6 g" for an 8 or a 9. If all numbers end with
    the same one, that isn't a coincidence.
    """
    bare = {
        nutrient: row[0]
        for nutrient, row in rows.items()
        if nutrient != Nutrient.ENERGY and not row[0].unit
    }
    ends = {number.text[1:][-1:] for number in bare.values()}  # Empty after one digit.
    if len(bare) < MIN_ROWS or ends not in ({"8"}, {"9"}):
        return rows
    return rows | {
        nutrient: [number._replace(text=number.text[:-1], unit="g")]
        for nutrient, number in bare.items()
    }


def fits_together(rows: Rows) -> bool:
    """Whether the numbers of a table explain each other."""
    if not {
        Nutrient.ENERGY,
        Nutrient.CARBOHYDRATE,
        Nutrient.TOTAL_SUGARS,
    } <= rows.keys() or is_unsure(Nutrient.TOTAL_SUGARS, rows):
        return False
    values = {nutrient: row[0].value for nutrient, row in rows.items()}
    carbohydrate, total = values[Nutrient.CARBOHYDRATE], values[Nutrient.TOTAL_SUGARS]
    added = values.get(Nutrient.ADDED_SUGARS, 0)
    if not added - ROUNDING <= total <= carbohydrate + ROUNDING:
        return False

    # A label without a row for fat has none. If we only missed that row, the energy
    # doesn't fit. Some tables count fibre as carbohydrate, and some don't.
    expected = sum(kcal * values.get(n, 0) for n, kcal in KCAL_PER_GRAM.items())
    fibre = values.get(Nutrient.FIBRE, 0)
    least = expected - KCAL_PER_GRAM[Nutrient.CARBOHYDRATE] * min(fibre, carbohydrate)
    most = expected + KCAL_PER_GRAM_OF_FIBRE * fibre
    for energy in read_energy(rows[Nutrient.ENERGY]):
        error = max(energy * MAX_ENERGY_ERROR, MIN_ENERGY_ERROR)
        if least - error <= energy <= most + error:
            return True
    return False


def read_added_sugars(rows: Rows) -> float | None:
    if Nutrient.ADDED_SUGARS not in rows or is_unsure(Nutrient.ADDED_SUGARS, rows):
        return None
    return rows[Nutrient.ADDED_SUGARS][0].value


def is_unsure(nutrient: Nutrient, rows: Rows) -> bool:
    """Whether the reader can have missed the point of a number, or misread its g.

    Then 2.2 becomes "22", and "2.4 g" becomes "2.49". We only notice that because
    the other numbers have a point, or a unit.
    """
    number = rows[nutrient][0]
    others = [rows[n][0] for n in KCAL_PER_GRAM if n in rows]
    if number.confidence < CLEAR_CONFIDENCE:
        return True
    if len(number.text) == 1:
        return False
    if number.text.isdigit() and all("." in other.text for other in others):
        return True
    is_bare = not number.unit and any(other.unit for other in others)
    return is_bare and number.text[-1] in "89"


def read_energy(numbers: list[Piece]) -> list[float]:
    """Return what the energy can be in kcal. Many packets print it in kJ too."""
    in_kcal = [number.value for number in numbers if number.unit != "kj"]
    in_kj = [number.value for number in numbers if number.unit not in ("kcal", "cal")]
    return [*in_kcal, *(value / KJ_PER_KCAL for value in in_kj)]
