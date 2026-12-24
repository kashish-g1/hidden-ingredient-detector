import re

from pydantic import BaseModel
from rapidfuzz.distance import Levenshtein

from app.pipeline.ocr import OcrLine
from app.pipeline.separate import is_inside_brackets

MAX_HEADING_TYPOS = 2
MIN_CONFIDENCE = 0.5  # Below this, the text is mostly nonsense.
CLEAR_CONFIDENCE = 0.8  # Below this, expect mistakes.
WORD = re.compile(r"[A-Za-z]+")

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
    """Return where the list starts, just after the "Ingredients" heading."""
    headings = [
        word.end()
        for word in WORD.finditer(text)
        if Levenshtein.distance(word.group().lower(), "ingredients")
        <= MAX_HEADING_TYPOS
    ]
    for end in headings:
        if text[end:].lstrip().startswith(":"):
            return end
    return headings[0] if headings else None


def count_unclear(lines: list[OcrLine]) -> int:
    return sum(line.confidence < CLEAR_CONFIDENCE for line in lines)


def extract_ingredient_text(lines: list[OcrLine]) -> IngredientText:
    """Keep only the ingredient list from everything read on the label."""
    # An unreadable line becomes a blank one, so line numbers still match.
    text = "\n".join(
        line.text if line.confidence >= MIN_CONFIDENCE else "" for line in lines
    )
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
                unclear_lines=count_unclear(lines[first:last]),
            )
    ingredients, rest = cut(text, WARNING)
    if not ingredients.strip():
        ingredients, rest = text, ""
    return IngredientText(
        text=ingredients.strip(),
        rest=rest,
        heading_found=False,
        unclear_lines=count_unclear(lines),
    )


def cut(text: str, pattern: re.Pattern[str]) -> tuple[str, str]:
    """Split a text in two, just before the first match outside brackets."""
    for match in pattern.finditer(text):
        if not is_inside_brackets(text, match.start()):
            return text[: match.start()], text[match.start() :]
    return text, ""
