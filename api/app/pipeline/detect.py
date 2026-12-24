import re
from enum import StrEnum
from pathlib import Path

from pydantic import BaseModel
from rapidfuzz.distance import Levenshtein

from app.dictionary import (
    SUGAR_CATEGORIES,
    Category,
    GuardList,
    SugarDictionary,
    SugarEntry,
    combine,
    load_dictionary,
    load_guards,
)
from app.pipeline.normalize import normalize_name
from app.pipeline.rate import Concern
from app.pipeline.separate import Ingredient, Share

MIN_FUZZY_LENGTH = 5
MAX_TYPOS = 1

# Most sugars end in -ose, so this finds ones that the dictionary doesn't have.
SUGAR_ENDING = re.compile(r"\b(?!\w*cellulose)\w{4,}ose\b")

# What a colour or a flavouring is made of is there in tiny amounts.
TINY_AMOUNT = re.compile(r"\b(colou?r|flavou?r)(s|ings?)?\b")


class MatchMethod(StrEnum):
    EXACT = "exact"
    PHRASE = "phrase"
    FUZZY = "fuzzy"
    ENDING = "ending"


class SugarMatch(BaseModel):
    label_text: str
    position: int
    rank: int  # Its place in the list, if there were no brackets.
    inside: str | None
    sugar: SugarEntry
    method: MatchMethod
    share: Share | None = None
    concern: Concern | None = None

    @property
    def is_sugar(self) -> bool:
        return self.sugar.category in SUGAR_CATEGORIES

    @property
    def is_all_sugar(self) -> bool:
        """Whether the ingredient is a sugar, and doesn't just mention one."""
        return self.is_sugar and self.method == MatchMethod.EXACT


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


def describe_unknown(name: str) -> SugarEntry:
    return SugarEntry(
        name=name,
        category=Category.AMBIGUOUS,
        reason="We don't know this one, but names that end in -ose are often sugars.",
        source="Its ending",
    )


def find_share(ingredient: Ingredient, method: MatchMethod) -> Share | None:
    """Return how much of the packet a sugar in this ingredient can be."""
    if ingredient.share is None or method == MatchMethod.EXACT:
        return ingredient.share
    return Share(low=0, high=ingredient.share.high)  # Maybe only a part is sugar.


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
            position = ingredient.position
            matches += self._check(ingredient, position, rank=position)
        return matches

    def _check(
        self,
        ingredient: Ingredient,
        position: int,
        rank: int,
        inside: str | None = None,
    ) -> list[SugarMatch]:
        """Check one ingredient, then everything in its brackets."""
        matches = [
            SugarMatch(
                label_text=ingredient.name,
                position=position,
                rank=rank,
                inside=inside,
                sugar=entry,
                method=method,
                share=find_share(ingredient, method),
            )
            for entry, method in self._look_up(ingredient.name)
        ]
        if any(match.is_all_sugar for match in matches):
            return matches  # Its brackets only say what this sugar is made of.
        if TINY_AMOUNT.search(normalize_name(ingredient.words_before_brackets)):
            return matches

        for child in ingredient.children:
            # The second thing in ingredient 3 is at most half of a third, so it
            # can't be more than ingredient 6 could be.
            child_rank = rank * child.position
            matches += self._check(child, position, child_rank, ingredient.name)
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
        misspelled = self._find_misspelled(remaining)
        found += [(entry, MatchMethod.FUZZY) for entry in misspelled]
        if not misspelled:
            found += [
                (describe_unknown(word), MatchMethod.ENDING)
                for word in SUGAR_ENDING.findall(remaining)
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
