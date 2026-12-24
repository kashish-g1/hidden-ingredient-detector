import re
from typing import Annotated

from pydantic import BaseModel, PlainSerializer

SEPARATORS = ",;"
OPENING = "([{"
CLOSING = ")]}"
BRACKET = re.compile(f"[{re.escape(OPENING)}]")
PERCENT = re.compile(r"(\d+(?:\.\d+)?)\s*%")
PLURAL = re.compile(r"(?<=\w)\(s\)", re.IGNORECASE)  # As in "Flavour(s)".
# A new sentence isn't part of the last ingredient, such as "Contains added
# flavours" or "*As flavouring agent" after "Seasoning (sugar, salt)."
STATEMENT = re.compile(
    r"""(?: ^ | (?<=[.)\]}]\s) ) contains\b
    | (?<=[)\]}]\.\s) \S
    | (?<=[.)\]}]\n) [*†‡#^] \s? (?=[a-z])""",
    re.IGNORECASE | re.MULTILINE | re.VERBOSE,
)
FOOTNOTE_MARKS = "*†‡#^"
MAX_NESTING = 10

# We round only when sending a result, so that rounding errors don't add up.
Percent = Annotated[
    float, PlainSerializer(lambda value: round(value, 1), return_type=float)
]


class Share(BaseModel):
    """The least and the most there can be of something, in percent."""

    low: Percent
    high: Percent


class Ingredient(BaseModel):
    position: int
    raw: str
    name: str
    percent: float | None = None
    share: Share | None = None
    children: list["Ingredient"] = []

    @property
    def words_before_brackets(self) -> str:
        """This says what the brackets are about: "Flavours" in "Flavours (milk)"."""
        return BRACKET.split(self.raw, maxsplit=1)[0]


def find_unclosed_brackets(text: str) -> set[int]:
    """Return the positions of opening brackets that are never closed."""
    open_positions: list[int] = []
    for index, char in enumerate(text):
        if char in OPENING:
            open_positions.append(index)
        elif char in CLOSING and open_positions:
            open_positions.pop()
    return set(open_positions)


def is_inside_brackets(text: str, position: int) -> bool:
    """Whether a bracket is opened before this position, and closed after it."""
    still_open = find_unclosed_brackets(text[:position])
    return not still_open <= find_unclosed_brackets(text)


def split_ingredients(text: str) -> list[str]:
    """Split on commas and semicolons that are not inside brackets."""
    unclosed = find_unclosed_brackets(text)
    statements = {match.start() for match in STATEMENT.finditer(text)}
    parts: list[str] = []
    current = ""
    depth = 0

    for index, char in enumerate(text):
        if index in statements and depth == 0:
            parts.append(current)
            current = ""
        if char in SEPARATORS and depth == 0:
            parts.append(current)
            current = ""
            continue
        if char in OPENING and index not in unclosed:
            depth += 1
        elif char in CLOSING and depth > 0:
            depth -= 1
        current += char
    parts.append(current)

    cleaned = [part.strip(" \t\n.") for part in parts]
    return [part for part in cleaned if part]


def extract_brackets(text: str) -> tuple[str, list[str]]:
    """Return the text outside brackets, and the contents of each bracket."""
    unclosed = find_unclosed_brackets(text)
    outside = ""
    inside = ""
    groups: list[str] = []
    depth = 0

    for index, char in enumerate(text):
        if char in OPENING and index not in unclosed:
            depth += 1
            if depth == 1:
                continue
        elif char in CLOSING and depth > 0:
            depth -= 1
            if depth == 0:
                groups.append(inside)
                inside = ""
                outside += " "
                continue
        if depth == 0:
            outside += char
        else:
            inside += char
    return outside, groups


def parse_ingredient(raw: str, position: int, depth: int = 0) -> Ingredient:
    if depth < MAX_NESTING:
        outside, groups = extract_brackets(PLURAL.sub("s", raw))
    else:
        outside, groups = raw, []
    match = PERCENT.search(outside)
    percent = float(match.group(1)) if match else None
    name = " ".join(PERCENT.sub(" ", outside).split()).strip(FOOTNOTE_MARKS + " ")

    children: list[Ingredient] = []
    for group in groups:
        for part in split_ingredients(group):
            child = parse_ingredient(part, len(children) + 1, depth + 1)
            if child.name:
                children.append(child)
                continue
            children += child.children
            if percent is None:
                percent = child.percent

    for number, child in enumerate(children, start=1):
        child.position = number

    return Ingredient(
        position=position, raw=raw, name=name, percent=percent, children=children
    )


def parse_ingredients(text: str) -> list[Ingredient]:
    """Turn label text into ingredients, in the order they are printed."""
    return [
        parse_ingredient(raw, position)
        for position, raw in enumerate(split_ingredients(text), start=1)
    ]
