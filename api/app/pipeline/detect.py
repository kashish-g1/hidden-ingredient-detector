from pydantic import BaseModel

from app.dictionary import SugarDictionary, SugarEntry
from app.pipeline.normalize import normalize_name
from app.pipeline.separate import Ingredient


class SugarMatch(BaseModel):
    label_text: str
    position: int
    inside: str | None
    sugar: SugarEntry


def build_index(dictionary: SugarDictionary) -> dict[str, SugarEntry]:
    """Map every known sugar name to its dictionary entry."""
    return {
        normalize_name(name): entry
        for entry in dictionary.sugars
        for name in [entry.name, *entry.synonyms]
    }


def find_in_ingredient(
    ingredient: Ingredient,
    index: dict[str, SugarEntry],
    position: int,
    inside: str | None = None,
) -> list[SugarMatch]:
    """Check one ingredient, then everything in its brackets."""
    matches: list[SugarMatch] = []
    entry = index.get(normalize_name(ingredient.name))
    if entry is not None:
        matches.append(
            SugarMatch(
                label_text=ingredient.name,
                position=position,
                inside=inside,
                sugar=entry,
            )
        )
    for child in ingredient.children:
        matches += find_in_ingredient(child, index, position, inside=ingredient.name)
    return matches


def detect_sugars(
    ingredients: list[Ingredient], index: dict[str, SugarEntry]
) -> list[SugarMatch]:
    """Return every sugar found, in label order."""
    matches: list[SugarMatch] = []
    for ingredient in ingredients:
        matches += find_in_ingredient(ingredient, index, ingredient.position)
    return matches