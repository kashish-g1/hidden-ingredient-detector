import re

from pydantic import BaseModel
from rapidfuzz.distance import Levenshtein

from app.pipeline.layout import Row
from app.pipeline.separate import is_inside_brackets

MAX_HEADING_TYPOS = 2
WORD = re.compile(r"[A-Za-z]+")
END_OF_HEADING = re.compile(r"[ :;.-]*\n?")  # The list can start in the next row.

# Headings and lines that come after the ingredient list.
NEXT_SECTION = r"""
      \bnutrition(?:al)?\s+(?:information|facts|values?|info)\b
    | \b(?:manufactured|marketed|packed|imported)(?:\s*(?:&|and)\s*\w+)?\s+by\b
    | \bnet\s+(?:weight|wt|quantity|qty)\b
    | \bbest\s+before\b
    | \bstore\s+in\b
"""

# A factory where the food can touch other foods.
SHARED_FACTORY = r"""
    \b(?:made|manufactured|processed|produced|packed|prepared)\s+(?:in|on)
    \s+(?:a|an|the|shared|equipment)\b
"""

# What the packet says about allergens comes after the list too.
ALLERGEN_WARNING = rf"""
      \ballerg(?:ens?|y)\b
    | \bmay\s+(?:also\s+)?contains?\b
    | \bdoes\s+not\s+contain\b
    | (?: ^ | (?<=[.)\]}}]) | (?<=[.)\]}}]\s) ) contains?\s*:?\s*
      (?:no|traces?|cereals?|gluten|wheat|oats?|barley|rye|milk|dairy|lactose|eggs?
        |fish|shellfish|crustaceans?|soya?|soya?beans?|\w*nuts?|(?:tree|pine)\s+nuts?
        |almonds?|cashews?|pistachios?|pecans?|macadamia|brazil|sesame|mustard
        |sulphites?)\b
    | {SHARED_FACTORY}
"""

FLAGS = re.IGNORECASE | re.MULTILINE | re.VERBOSE
WARNING = re.compile(ALLERGEN_WARNING, FLAGS)
END_OF_LIST = re.compile(f"{NEXT_SECTION} | {ALLERGEN_WARNING}", FLAGS)


class IngredientText(BaseModel):
    text: str
    rest: str  # The other text on the label, such as "May contain nuts".
    heading_found: bool
    unclear_lines: int


def find_list_start(text: str) -> int | None:
    """Return where the list starts, after the "Ingredients" heading."""
    headings = [
        word.end()
        for word in WORD.finditer(text)
        if Levenshtein.distance(word.group().lower(), "ingredients")
        <= MAX_HEADING_TYPOS
    ]
    if not headings:
        return None
    with_colon = [end for end in headings if text[end:].lstrip().startswith(":")]
    end = (with_colon or headings)[0]
    return END_OF_HEADING.match(text, end).end()


def count_unclear(rows: list[Row], everything: list[Row]) -> int:
    """Count the rows of the list that can have mistakes, or miss some words.

    A reflection can cut a row in two, and then the second half is somewhere else.
    We notice that when two rows are beside each other, within the width of the list.
    """
    left = min((row.left for row in rows), default=0)
    right = max((row.right for row in rows), default=0)
    inside = [row for row in everything if left <= row.middle <= right]
    return sum(
        not row.is_clear
        or any(row.is_beside(other) for other in inside if other is not row)
        for row in rows
    )


def extract_ingredient_text(rows: list[Row]) -> IngredientText:
    """Keep only the ingredient list from everything read on the label."""
    text = "\n".join(row.text for row in rows)
    start = find_list_start(text)
    if start is not None:
        section, rest = cut(text[start:], END_OF_LIST)
        ingredients = section.lstrip(" \n:;.-").rstrip()
        if ingredients:
            first = text.count("\n", 0, start)
            last = first + len(section.splitlines())
            return IngredientText(
                text=ingredients,
                rest=f"{text[:start]}\n{rest}",
                heading_found=True,
                unclear_lines=count_unclear(rows[first:last], everything=rows),
            )
    ingredients, rest = cut(text, WARNING)
    if not ingredients.strip():
        ingredients, rest = text, ""
    return IngredientText(
        text=ingredients.strip(),
        rest=rest,
        heading_found=False,
        unclear_lines=count_unclear(rows, everything=rows),
    )


def cut(text: str, pattern: re.Pattern[str]) -> tuple[str, str]:
    """Split a text in two, just before the first match outside brackets."""
    for match in pattern.finditer(text):
        if not is_inside_brackets(text, match.start()):
            return text[: match.start()], text[match.start() :]
    return text, ""
