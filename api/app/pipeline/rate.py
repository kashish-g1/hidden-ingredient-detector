"""Our rule of thumb for how much sugar is a lot. It is not a medical score."""

from enum import StrEnum
from typing import NamedTuple

from app.pipeline.separate import Share


class Concern(StrEnum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class Limits(NamedTuple):
    """The most that is still low, and the most that is still medium."""

    low: float
    medium: float


# In grams per 100 g of food or 100 ml of a drink. India lets a packet say "low
# sugar" up to the first number. Chile requires a warning above the second.
FOOD_LIMITS = Limits(low=5, medium=10)
DRINK_LIMITS = Limits(low=2.5, medium=5)

TOP_OF_LIST = 3


def rate_percent(percent: float, limits: Limits) -> Concern:
    if percent <= limits.low:
        return Concern.LOW
    return Concern.MEDIUM if percent <= limits.medium else Concern.HIGH


def rate_rank(rank: float, count: int) -> Concern:
    """Rate a sugar by its place in a list that goes from most to least."""
    if rank <= TOP_OF_LIST:
        return Concern.HIGH
    return Concern.MEDIUM if rank <= count / 2 else Concern.LOW


def rate(rank: float, count: int, share: Share | None, limits: Limits) -> Concern:
    """Rate a sugar by its place in the list, as far as its share allows."""
    by_rank = rate_rank(rank, count)
    if share is None:
        return by_rank
    lowest = rate_percent(share.low, limits)
    highest = rate_percent(share.high, limits)
    # The middle one of the three is never below the lowest or above the highest.
    return sorted([lowest, by_rank, highest], key=list(Concern).index)[1]
