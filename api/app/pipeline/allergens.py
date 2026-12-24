"""Finds allergens in the ingredient list, and in the packet's own warning."""

import re
from pathlib import Path

from pydantic import BaseModel

from app.dictionary import AllergenDictionary, AllergenEntry, load_allergens
from app.pipeline.detect import TINY_AMOUNT
from app.pipeline.extract import FLAGS, NEXT_SECTION, SHARED_FACTORY
from app.pipeline.names import Finding, make_pattern, search, simplify_name
from app.pipeline.separate import Ingredient

MAX_WARNING = 200  # In letters. After that, the packet is about something else.

# Each marker says what the words after it are about, up to the next marker.
MARKERS = re.compile(
    rf"""
    (?P<traces>
        \bmay\s+(?:also\s+)?contains?\b
      | \btraces?\b
      | \balso\s+(?:processes|handles|packs|makes)\b
      | {SHARED_FACTORY}
        # "Added flavours (butter)" is about the taste, not about real butter.
      | \bflavou?r(?:s|ings?)?\b
    )
    | (?P<contains>
        \bcontains\b
      | (?<!not\s)(?<!that\s)(?<!which\s)\bcontain\b
      | \ballerg(?:ens?|y)(?:\s+(?:information|info|advice|warning))?\s*[:\n-]
    )
    | (?P<other>
        \b(?:no|not|without|free\s+(?:of|from))\b
      | \b\w+[ -]free\b
        # A full stop before one or two words can be a misread comma.
      | [.!](?=\s+\w+\s+(?!and\b|or\b)\w+\s+\w)
      | {NEXT_SECTION}
    )
    """,
    FLAGS,
)
MAY_CONTAIN = re.compile(r"\bmay contain\b|\btraces?\b")
OIL = re.compile(r"\boils?\b")


class Allergen(BaseModel):
    name: str
    found_in: list[str]  # Ingredients. Empty if only the warning names it.


class Allergens(BaseModel):
    contains: list[Allergen]
    may_contain: list[Allergen]


def split_warning(text: str) -> tuple[str, str]:
    """Return what the packet says it contains, and what it may contain."""
    parts: dict[str, list[str]] = {"contains": [], "traces": [], "other": []}
    about, start = "other", 0
    for marker in MARKERS.finditer(text):
        parts[about].append(text[start : marker.start()])
        about, start = marker.lastgroup or "other", marker.end()
    parts[about].append(text[start:])

    contains = " ".join(part[:MAX_WARNING] for part in parts["contains"])
    traces = " ".join(part[:MAX_WARNING] for part in parts["traces"])
    return contains, traces


def write_place(finding: Finding) -> str:
    """Return the name, with what it's in: "Vegetable Oil (Soybean)"."""
    return f"{finding.inside} ({finding.name})" if finding.inside else finding.name


class AllergenNames:
    """Everything that one allergen can be called on a label."""

    def __init__(self, entry: AllergenEntry, kinds: list[AllergenEntry]) -> None:
        better_names = [name for kind in kinds for name in [kind.name, *kind.names]]
        self.with_oil = entry.with_oil
        self.sure = make_pattern([entry.name, *entry.names])
        self.maybe = make_pattern(entry.maybe)
        self.better = make_pattern(better_names)
        self.unless = make_pattern([*entry.unless, *better_names])
        self.not_sure = make_pattern([*entry.unless, *better_names, *entry.maybe])

    def find(self, ingredients: list[Ingredient]) -> tuple[list[str], list[str]]:
        """Return the ingredients that have it, and the ones that may have it."""
        contains, may_contain = [], []
        for finding, _ in search(self.sure, self.not_sure, ingredients):
            places = may_contain if self._is_weak(finding) else contains
            places.append(write_place(finding))
        for finding, _ in search(self.maybe, self.unless, ingredients):
            may_contain.append(write_place(finding))
        return list(dict.fromkeys(contains)), list(dict.fromkeys(may_contain))

    def _is_weak(self, finding: Finding) -> bool:
        """Almost nothing of a food is left in its flavour or its refined oil."""
        for name in [finding.name, finding.inside or ""]:
            words = simplify_name(name).split(" in ")[0]  # "Nuts roasted in oil".
            if TINY_AMOUNT.search(words) or MAY_CONTAIN.search(words):
                return True
            if OIL.search(words) and not self.with_oil:
                return True
        return False

    def are_in(self, warning: str) -> bool:
        """Look in a warning. It only lists allergens, so "soy milk" is both."""
        text = self.better.sub("|", simplify_name(warning))
        return self.sure.search(text) is not None


class AllergenFinder:
    def __init__(self, dictionary: AllergenDictionary) -> None:
        entries = {entry.name: entry for entry in dictionary.allergens}
        self.allergens = [
            (entry, AllergenNames(entry, [entries[kind] for kind in entry.kinds]))
            for entry in dictionary.allergens
        ]

    def find(self, ingredients: list[Ingredient], rest: str) -> Allergens:
        """Look in the ingredients, and in the other text for a warning."""
        said, traced = split_warning(rest)
        contains: dict[str, Allergen] = {}
        may_contain: dict[str, Allergen] = {}
        for entry, names in self.allergens:
            sure, maybe = names.find(ingredients)
            is_sure = bool(sure) or names.are_in(said)
            if any(kind in contains for kind in entry.kinds):
                # "Nuts" says nothing new when we know which nuts there are.
                is_sure, maybe = False, []

            if is_sure:
                contains[entry.name] = Allergen(name=entry.name, found_in=sure)
            elif maybe or names.are_in(traced):
                named = contains.keys() | may_contain.keys()
                is_other = any(kind in named for kind in entry.kinds)
                name = f"other {entry.name}" if is_other else entry.name
                may_contain[name] = Allergen(name=name, found_in=maybe)
        return Allergens(
            contains=list(contains.values()), may_contain=list(may_contain.values())
        )


def build_allergen_finder(folder: Path) -> AllergenFinder:
    return AllergenFinder(load_allergens(folder / "allergens.yaml"))
