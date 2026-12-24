import re

from pydantic import BaseModel
from rapidfuzz.distance import Levenshtein

from app.pipeline.layout import Row
from app.pipeline.separate import is_inside_brackets

HEADING = "ingredients"
MAX_HEADING_TYPOS = 2
MIN_HEADING_LETTERS = 6  # Of a heading that starts outside the photo.
WORD = re.compile(r"[A-Za-z]+")
END_OF_HEADING = re.compile(r"[ :;.-]*\n?")  # The list can start in the next row.

# Headings and lines that come after the ingredient list.
NEXT_SECTION = r"""
      \bnutrition(?:al)?\s+(?:information|facts|values?|info)\b
    | \b(?:manufactured|marketed|packed|imported)(?:\s*(?:&|and)\s*\w+)?\s+by\b
    | \bnet\s+(?:weight|wt|quantity|qty)\b
    | \b(?:best\s+before | use\s+by)\b
    | \bstor(?:e\s+in | age\s+conditions?)\b
    | \bfor\s+(?:any\s+)?(?:feedback|quer(?:y|ies)|complaints?)\b
    | \b(?:contact\s+us | (?:consumer|customer)\s+care)\b
    | \b(?:batch|lic(?:en[cs]e)?)\W*no\b
    | \bnumber\s+of\s+serv\w+\b
    | [(\[]? \b(?:numbers?\s+in\s+brackets? | ins\W+international)\b
    | \bproprietary\s+food\b
    | \bfssai\b
"""

# A factory where the food can touch other foods.
SHARED_FACTORY = r"""
    \b(?:made|manufactured|processed|produced|packed|prepared)\s+(?:in|on)
    \s+(?:a|an|the|shared|equipment)\b
"""

# The reader sometimes cuts off the start of "May", or finds it as "May y contain".
MAY_CONTAIN = r"\bm?a?y\s+(?:also\s+)?contains?\b"

# What the packet says about allergens comes after the list too.
ALLERGEN_WARNING = rf"""
      \ballerg(?:ens?|y)\b
    | {MAY_CONTAIN}
    | \bdoes\s+not\s+contain\b
    | (?: ^ | (?<=[.)\]}}]) | (?<=[.)\]}}]\s) ) contains?\s*:?\s*
      (?:no|traces?|cereals?|gluten|wheat|oats?|barley|rye|milk|dairy|lactose|eggs?
        |fish|shellfish|crustaceans?|soya?|soya?beans?|\w*nuts?|(?:tree|pine)\s+nuts?
        |almonds?|cashews?|pistachios?|pecans?|macadamia|brazil|sesame|mustard
        |sulphites?)\b
    | {SHARED_FACTORY}
"""

# One cell of the nutrition table, which is often right next to the list.
NUTRIENT = r"""
    energy | proteins? | carbohydrates? | sugars | cholesterol | sodium | iron
    | calcium | (?:dietary\s*)?fib(?:er|re)
    | (?:total|added|saturated|trans)\s*(?:sugars?|fats?|carbohydrates?)
"""
UNIT = r"(?:k?cal|kj|m?g|mcg|%)"
TABLE_CELL = rf"""
    ^ (?! .*[.,]$ | added\s+sugar$ )  # The list can have lines like these.
    [^\w(]* (?:
        (?:{NUTRIENT}) [\W\d]* {UNIT}? [\W\d]*
        | \d[\d.]* \s* {UNIT}?
        | (?:serv(?:e|ings?)\s*(?:size|per) | per\s*(?:serv|100)) .*
        | nutritional | rda
    ) [^\w),]* $
"""

FLAGS = re.IGNORECASE | re.MULTILINE | re.VERBOSE
WARNING = re.compile(ALLERGEN_WARNING, FLAGS)
CELL = re.compile(TABLE_CELL, FLAGS)
END_OF_LIST = re.compile(f"{NEXT_SECTION} | {ALLERGEN_WARNING}", FLAGS)


def is_table_cell(text: str) -> bool:
    """Whether a piece of text is from the nutrition table, such as "10.6 g"."""
    return CELL.search(text) is not None


class IngredientText(BaseModel):
    text: str
    rest: str  # The other text on the label, such as "May contain nuts".
    heading_found: bool
    unclear_lines: int


def is_heading(word: str) -> bool:
    """Whether a word is "Ingredients", with typos or without its first letters."""
    word = word.lower()
    if len(word) >= MIN_HEADING_LETTERS and HEADING.endswith(word):
        return True
    return Levenshtein.distance(word, HEADING) <= MAX_HEADING_TYPOS


def find_list_start(text: str) -> int | None:
    """Return where the list starts, after the "Ingredients" heading."""
    headings = [
        word.end() for word in WORD.finditer(text) if is_heading(word.group())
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
