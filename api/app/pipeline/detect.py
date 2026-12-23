import re
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel
from rapidfuzz.distance import Levenshtein

from app.dictionary import (
    GuardList,
    SugarDictionary,
    SugarEntry,
    combine,
    load_dictionary,
    load_guards,
)
from app.pipeline.normalize import normalize_name
from app.pipeline.separate import Ingredient


MIN_FUZZY_LENGTH = 5
MAX_TYPOS = 1


class MatchMethod(StrEnum):
    EXACT = "exact"
    PHRASE = "phrase"
    FUZZY = "fuzzy"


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
        found = [
            (self.index[phrase], MatchMethod.PHRASE)
            for phrase in self.sugar_pattern.findall(text)
        ]
        remaining = self.sugar_pattern.sub("|", text)
        found += [
            (entry, MatchMethod.FUZZY) for entry in self._find_misspelled(remaining)
        ]
        return found

    def _find_misspelled(self, text: str) -> list[SugarEntry]:
        """Find sugar names that are one typo away from words in the text."""
        words = text.split()
        found: list[SugarEntry] = []
        for name in sorted(self.index, key=len, reverse=True):
            if len(name) < MIN_FUZZY_LENGTH:
                continue
            size = len(name.split())
            for start in range(len(words) - size + 1):
                candidate = " ".join(words[start : start + size])
                if Levenshtein.distance(name, candidate) <= MAX_TYPOS:
                    found.append(self.index[name])
                    words[start : start + size] = ["|"]
                    break
        return found

    
def build_detector(folder: Path) -> SugarDetector:
    """Build a detector from all the dictionary files in a folder."""
    dictionary = combine(
        load_dictionary(folder / "sugars.yaml"),
        load_dictionary(folder / "sugars_off.yaml"),
    )
    return SugarDetector(dictionary, load_guards(folder / "guards.yaml"))