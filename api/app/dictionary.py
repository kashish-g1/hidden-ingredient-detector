from enum import StrEnum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.pipeline.normalize import normalize_name


class Category(StrEnum):
    ADDED_SUGAR = "added_sugar"
    SYRUP = "syrup"
    NATURAL_SUGAR = "natural_sugar"
    POLYOL = "polyol"
    SWEETENER = "sweetener"
    AMBIGUOUS = "ambiguous"


# The other categories are not sugars, but they are worth checking.
SUGAR_CATEGORIES = {Category.ADDED_SUGAR, Category.SYRUP, Category.NATURAL_SUGAR}


class SugarEntry(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str
    synonyms: list[str] = []
    category: Category
    reason: str
    source: str


class SugarDictionary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str
    sugars: list[SugarEntry]

    @model_validator(mode="after")
    def check_names_are_unique(self) -> "SugarDictionary":
        seen: dict[str, str] = {}
        for entry in self.sugars:
            for name in [entry.name, *entry.synonyms]:
                key = normalize_name(name)
                if key in seen:
                    raise ValueError(
                        f"'{name}' is listed under both '{seen[key]}' and '{entry.name}'"
                    )
                seen[key] = entry.name
        return self


def load_dictionary(path: Path) -> SugarDictionary:
    with path.open(encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return SugarDictionary.model_validate(data)


class GuardList(BaseModel):
    model_config = ConfigDict(extra="forbid")

    phrases: list[str] = Field(min_length=1)


def load_guards(path: Path) -> GuardList:
    with path.open(encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return GuardList.model_validate(data)


def combine(own: SugarDictionary, imported: SugarDictionary) -> SugarDictionary:
    """Add the imported names to our own. If both have a name, ours wins."""
    known = {
        normalize_name(name)
        for entry in own.sugars
        for name in [entry.name, *entry.synonyms]
    }
    extra: list[SugarEntry] = []
    for entry in imported.sugars:
        names = [
            name
            for name in [entry.name, *entry.synonyms]
            if normalize_name(name) not in known
        ]
        if names:
            extra.append(
                entry.model_copy(update={"name": names[0], "synonyms": names[1:]})
            )
    return SugarDictionary(version=own.version, sugars=own.sugars + extra)


class Rule(BaseModel):
    """What the law says, in simple words, with a link to the law itself."""

    model_config = ConfigDict(extra="forbid")

    text: str
    source: str


class ClaimTopic(BaseModel):
    """Something that packets make claims about, such as honey or palm oil."""

    model_config = ConfigDict(extra="forbid")

    name: str
    names: list[str] = []
    listed_as: list[str] = []
    maybe: list[str] = []
    doubt: str | None = None
    unless: list[str] = []
    kinds: list[str] = []
    instead: str | None = None
    is_any_sugar: bool = False
    rule: Rule | None = None


class ClaimDictionary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str
    shown_off_rule: Rule
    hundred_percent_rule: Rule
    left_out: list[ClaimTopic]
    shown_off: list[ClaimTopic]

    @model_validator(mode="after")
    def check_topics(self) -> "ClaimDictionary":
        """Reject names that mean two things, and topics that don't exist."""
        topics = self.left_out + self.shown_off
        names = [normalize_name(n) for t in topics for n in [t.name, *t.names]]
        repeated = {name for name in names if names.count(name) > 1}
        if repeated:
            raise ValueError(f"These names are listed twice: {sorted(repeated)}")

        known = {topic.name for topic in topics}
        for topic in topics:
            used = {*topic.kinds, *([topic.instead] if topic.instead else [])}
            if used - known:
                raise ValueError(f"'{topic.name}' uses unknown topics: {used - known}")
            if topic.maybe and not topic.doubt:
                raise ValueError(f"'{topic.name}' doesn't say why it can be in doubt")
        return self


def load_claims(path: Path) -> ClaimDictionary:
    with path.open(encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return ClaimDictionary.model_validate(data)


class AllergenEntry(BaseModel):
    """An allergen, with the names it can have on a label."""

    model_config = ConfigDict(extra="forbid")

    name: str
    names: list[str] = []
    maybe: list[str] = []
    unless: list[str] = []
    with_oil: bool = False
    kinds: list[str] = []


class AllergenDictionary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str
    allergens: list[AllergenEntry] = Field(min_length=1)

    @model_validator(mode="after")
    def check_kinds(self) -> "AllergenDictionary":
        """The precise names come first, so that they are found first."""
        known: set[str] = set()
        for entry in self.allergens:
            missing = set(entry.kinds) - known
            if missing:
                raise ValueError(f"'{entry.name}' comes before its kinds: {missing}")
            known.add(entry.name)
        return self


def load_allergens(path: Path) -> AllergenDictionary:
    with path.open(encoding="utf-8") as file:
        data = yaml.safe_load(file)
    return AllergenDictionary.model_validate(data)
