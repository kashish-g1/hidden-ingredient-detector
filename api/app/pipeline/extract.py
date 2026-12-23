import re

from pydantic import BaseModel
from rapidfuzz.distance import Levenshtein

from app.pipeline.ocr import OcrLine

MAX_HEADING_TYPOS = 2
MIN_CONFIDENCE = 0.5  # Below this, the text is mostly nonsense.
CLEAR_CONFIDENCE = 0.8  # Below this, expect mistakes.
WORD = re.compile(r"[A-Za-z]+")

# Text that shows the ingredient list has ended.
END_OF_LIST = re.compile(
    r"""
      \bnutrition(al)?\s+(information|facts|values?|info)\b
    | \ballerg(ens?|y)\b
    | (^|[.\n])\s*(may\s+)?contains?\s*:?\s*(wheat|gluten|milk|soya?|nuts?|peanuts?|eggs?)\b
    | \b(manufactured|marketed|packed|imported)(\s*(&|and)\s*\w+)?\s+by\b
    | \bnet\s+(weight|wt|quantity|qty)\b
    | \bbest\s+before\b
    | \bstore\s+in\b
    """,
    re.IGNORECASE | re.VERBOSE,
)


class IngredientText(BaseModel):
    text: str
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
        section = text[start:]
        end = END_OF_LIST.search(section)
        if end is not None:
            section = section[: end.start()]
        ingredients = section.lstrip(" \n:;.-").rstrip()
        if ingredients:
            first = text.count("\n", 0, start)
            last = first + len(section.splitlines())
            return IngredientText(
                text=ingredients,
                heading_found=True,
                unclear_lines=count_unclear(lines[first:last]),
            )
    return IngredientText(
        text=text.strip(), heading_found=False, unclear_lines=count_unclear(lines)
    )