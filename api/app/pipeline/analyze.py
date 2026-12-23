from collections.abc import Iterable

from pydantic import BaseModel

from app.dictionary import Category
from app.pipeline.detect import MatchMethod, SugarMatch

SUGAR_CATEGORIES = {Category.ADDED_SUGAR, Category.SYRUP, Category.NATURAL_SUGAR}


class Summary(BaseModel):
    sugars: list[str]
    possible_sugars: list[str]
    worth_checking: list[str]
    first_position: int | None
    in_first_three: bool
    message: str


def unique_names(matches: Iterable[SugarMatch]) -> list[str]:
    """Return each standard name once, in label order."""
    return list(dict.fromkeys(match.sugar.name for match in matches))


def build_message(
    sugars: list[str],
    possible: list[str],
    worth_checking: list[str],
    first_position: int | None,
) -> str:
    if sugars:
        count = "1 sugar" if len(sugars) == 1 else f"{len(sugars)} different sugars"
        extra = f", plus {len(possible)} possible" if possible else ""
        message = f"{count} found{extra}."
    elif possible:
        plural = "" if len(possible) == 1 else "s"
        message = f"{len(possible)} possible sugar{plural} found."
    else:
        message = (
            "No sugars found in the text we read. "
            "This does not mean the product is sugar-free."
        )

    if first_position is not None:
        message += f" The first is ingredient number {first_position}."
    if worth_checking:
        message += f" Also worth checking: {', '.join(worth_checking)}."
    return message


def summarize(matches: list[SugarMatch]) -> Summary:
    """Turn the matches into findings a person can use."""
    sugar_matches = [m for m in matches if m.sugar.category in SUGAR_CATEGORIES]
    other_matches = [m for m in matches if m.sugar.category not in SUGAR_CATEGORIES]

    sugars = unique_names(m for m in sugar_matches if m.method != MatchMethod.FUZZY)
    possible = [name for name in unique_names(sugar_matches) if name not in sugars]
    worth_checking = unique_names(other_matches)
    first_position = min((m.position for m in sugar_matches), default=None)

    return Summary(
        sugars=sugars,
        possible_sugars=possible,
        worth_checking=worth_checking,
        first_position=first_position,
        in_first_three=first_position is not None and first_position <= 3,
        message=build_message(sugars, possible, worth_checking, first_position),
    )