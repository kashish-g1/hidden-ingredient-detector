"""Looks for names in an ingredient list, also inside brackets."""

import re
from collections.abc import Iterator

from pydantic import BaseModel

from app.pipeline.detect import build_phrase_pattern
from app.pipeline.normalize import normalize_name
from app.pipeline.separate import Ingredient, Share

ADDITIVE_CODE = re.compile(r"((ins|e)[\s-]*)?\d{3,4}\b", re.IGNORECASE)
CODE_IN_NAME = re.compile(r"\b(?:ins|e)? ?(\d{3,4})\b(?! ?(?:mg|mcg|g|kg|ml|iu)\b)")


class Finding(BaseModel):
    """An ingredient that has one of the names we looked for."""

    name: str
    position: int
    inside: str | None
    share: Share | None


def simplify_name(name: str) -> str:
    """Write a name in one way, so that E211, INS-211 and 211 are the same."""
    return " ".join(CODE_IN_NAME.sub(r" ins \1", normalize_name(name)).split())


def make_pattern(names: list[str]) -> re.Pattern[str]:
    if not names:
        return re.compile(r"(?!)")  # This never matches.
    return build_phrase_pattern(list(map(simplify_name, names)))


def write_name(ingredient: Ingredient) -> str:
    """Return a name with its codes, as in "Preservative (INS 211)"."""
    codes = [c.name for c in ingredient.children if ADDITIVE_CODE.match(c.name)]
    return f"{ingredient.name} ({', '.join(codes)})" if codes else ingredient.name


def search(
    names: re.Pattern[str],
    unless: re.Pattern[str],
    ingredients: list[Ingredient],
    inside: str | None = None,
    position: int | None = None,
) -> Iterator[tuple[Finding, Ingredient]]:
    """Look for names in every ingredient, and then in its brackets."""
    for ingredient in ingredients:
        place = position or ingredient.position
        if names.search(unless.sub("|", simplify_name(ingredient.name))):
            finding = Finding(
                name=write_name(ingredient),
                position=place,
                inside=inside,
                share=ingredient.share,
            )
            yield finding, ingredient
        else:
            children = ingredient.children
            yield from search(names, unless, children, ingredient.name, place)
