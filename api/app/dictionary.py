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