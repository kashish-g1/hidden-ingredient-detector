from collections.abc import Iterable

from pydantic import BaseModel

from app.pipeline.detect import MatchMethod, SugarMatch
from app.pipeline.normalize import normalize_name
from app.pipeline.rate import DRINK_LIMITS, FOOD_LIMITS, Concern, Limits, rate
from app.pipeline.separate import Ingredient, Share


class Summary(BaseModel):
    sugars: list[str]
    possible_sugars: list[str]
    worth_checking: list[str]
    first_position: int | None
    message: str


class Rating(BaseModel):
    """How much sugar there is in the product, as far as the label tells."""

    concern: Concern
    share: Share | None
    is_drink: bool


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
    sugar_matches = [match for match in matches if match.is_sugar]
    other_matches = [match for match in matches if not match.is_sugar]

    sugars = unique_names(m for m in sugar_matches if m.method != MatchMethod.FUZZY)
    possible = [name for name in unique_names(sugar_matches) if name not in sugars]
    worth_checking = unique_names(other_matches)
    first_position = min((m.position for m in sugar_matches), default=None)

    return Summary(
        sugars=sugars,
        possible_sugars=possible,
        worth_checking=worth_checking,
        first_position=first_position,
        message=build_message(sugars, possible, worth_checking, first_position),
    )


def is_drink(ingredients: list[Ingredient]) -> bool:
    """A product with more water than anything else is probably a drink."""
    return any("water" in normalize_name(i.name).split() for i in ingredients[:1])


def choose_limits(ingredients: list[Ingredient]) -> Limits:
    return DRINK_LIMITS if is_drink(ingredients) else FOOD_LIMITS


def rate_matches(
    matches: list[SugarMatch], ingredients: list[Ingredient]
) -> list[SugarMatch]:
    """Rate every sugar on its own."""
    count = len(ingredients)
    limits = choose_limits(ingredients)
    rated = []
    for match in matches:
        if match.is_sugar:
            concern = rate(match.rank, count, match.share, limits)
            match = match.model_copy(update={"concern": concern})
        rated.append(match)
    return rated


def rate_product(
    matches: list[SugarMatch], ingredients: list[Ingredient]
) -> Rating | None:
    """Rate all the sugars together."""
    sugars = [match for match in matches if match.is_sugar]
    if not sugars:
        return None

    # Splitting sugar into several kinds moves each one down the list. This is
    # the place they would have if they were one ingredient.
    rank = 1 / sum(1 / sugar.rank for sugar in sugars)
    share = add_up_shares(sugars, ingredients)
    return Rating(
        concern=rate(rank, len(ingredients), share, choose_limits(ingredients)),
        share=share,
        is_drink=is_drink(ingredients),
    )


def add_up_shares(
    sugars: list[SugarMatch], ingredients: list[Ingredient]
) -> Share | None:
    """Work out the least and the most sugar there can be in the whole packet."""
    if ingredients[0].share is None:
        return None  # The label doesn't print enough to tell.

    low = high = other_low = other_high = 0.0
    for ingredient in ingredients:
        found = [sugar for sugar in sugars if sugar.position == ingredient.position]
        if any(sugar.is_all_sugar and sugar.inside is None for sugar in found):
            low += ingredient.share.low
            high += ingredient.share.high
            continue
        sugar_low = sum(sugar.share.low for sugar in found)
        sugar_high = sum(sugar.share.high for sugar in found)
        sugar_high = min(sugar_high, ingredient.share.high)
        low += sugar_low
        high += sugar_high
        other_low += max(0, ingredient.share.low - sugar_high)
        other_high += ingredient.share.high - sugar_low

    if any(ingredient.percent is None for ingredient in ingredients):
        # Everything adds up to 100, so what isn't sugar limits what is.
        low = max(low, 100 - other_high)
        high = min(high, 100 - other_low)
    return Share(low=low, high=high)
