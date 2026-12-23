import re

from pydantic import BaseModel
from rapidfuzz.distance import Levenshtein

from app.pipeline.ocr import OcrLine

MAX_HEADING_TYPOS = 2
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


def extract_ingredient_text(lines: list[OcrLine]) -> IngredientText:
    """Keep only the ingredient list from everything read on the label."""
    text = "\n".join(line.text for line in lines)
    start = find_list_start(text)
    if start is not None:
        section = text[start:].lstrip(" \n:;.-")
        end = END_OF_LIST.search(section)
        if end is not None:
            section = section[: end.start()]
        section = section.strip()
        if section:
            return IngredientText(text=section, heading_found=True)
    return IngredientText(text=text, heading_found=False)