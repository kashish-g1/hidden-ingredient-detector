import re
from enum import StrEnum

from pydantic import BaseModel

from app.dictionary import GuardList, SugarDictionary, SugarEntry
from app.pipeline.normalize import normalize_name
from app.pipeline.separate import Ingredient


class MatchMethod(StrEnum):
    EXACT = "exact"
    PHRASE = "phrase"


class SugarMatch(BaseModel):
    label_text: str
    position: int
    inside: str | None
    sugar: SugarEntry
    method: MatchMethod


def build_index(dictionary: SugarDictionary) -> dict[str, SugarEntry]:
    """Map every known sugar name to its dictionary entry."""
    return {
        normalize_name(name): entry
        for entry in dictionary.sugars
        for name in [entry.name, *entry.synonyms]
    }


def build_phrase_pattern(phrases: list[str]) -> re.Pattern[str]:
    """Match any of the phrases as whole words, trying the longest first."""
    longest_first = sorted(phrases, key=len, reverse=True)
    return re.compile(r"\b(?:" + "|".join(map(re.escape, longest_first)) + r")\b")


class SugarDetector:
    def __init__(self, dictionary: SugarDictionary, guards: GuardList) -> None:
        self.index = build_index(dictionary)
        self.sugar_pattern = build_phrase_pattern(list(self.index))
        self.guard_pattern = build_phrase_pattern(
            [normalize_name(phrase) for phrase in guards.phrases]
        )

    def detect(self, ingredients: list[Ingredient]) -> list[SugarMatch]:
        """Return every sugar found, in label order."""
        matches: list[SugarMatch] = []
        for ingredient in ingredients:
            matches += self._check(ingredient, ingredient.position)
        return matches

    def _check(
        self, ingredient: Ingredient, position: int, inside: str | None = None
    ) -> list[SugarMatch]:
        """Check one ingredient, then everything in its brackets."""
        matches = [
            SugarMatch(
                label_text=ingredient.name,
                position=position,
                inside=inside,
                sugar=entry,
                method=method,
            )
            for entry, method in self._look_up(ingredient.name)
        ]
        for child in ingredient.children:
            matches += self._check(child, position, inside=ingredient.name)
        return matches

    def _look_up(self, name: str) -> list[tuple[SugarEntry, MatchMethod]]:
        text = normalize_name(name)
        if text in self.index:
            return [(self.index[text], MatchMethod.EXACT)]

        text = self.guard_pattern.sub("|", text)
        return [
            (self.index[phrase], MatchMethod.PHRASE)
            for phrase in self.sugar_pattern.findall(text)
        ]