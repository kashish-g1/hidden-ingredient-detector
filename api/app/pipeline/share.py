from app.pipeline.separate import Ingredient, Share

# Printed percentages are rounded, so they can add up to a little over 100.
MAX_PRINTED_TOTAL = 105


def estimate_shares(printed: list[float | None]) -> list[Share] | None:
    """Work out the least and the most there can be of each ingredient.

    Labels list ingredients from most to least, so one without a percentage is
    between the printed percentages around it. Everything adds up to 100.
    """
    known = [percent for percent in printed if percent is not None]
    if not known or known != sorted(known, reverse=True):
        return None
    if len(known) == len(printed):
        if sum(known) > MAX_PRINTED_TOTAL:
            return None
        return [Share(low=percent, high=percent) for percent in known]

    most = fill_gaps(printed, start=100)
    least = fill_gaps(printed[::-1], start=0)[::-1]
    room = 100 - sum(least)
    excess = sum(most) - 100
    if room < 0 or excess < 0:
        return None  # These numbers can't all be right.

    shares = []
    for index, percent in enumerate(printed):
        if percent is not None:
            shares.append(Share(low=percent, high=percent))
            continue
        # In a row of gaps, an ingredient has at most as much as each one before
        # it, and at least as much as each one after it.
        before = count_gaps(printed[index::-1])
        after = count_gaps(printed[index:])
        low = max(least[index], most[index] - excess / after)
        high = min(most[index], least[index] + room / before)
        shares.append(Share(low=low, high=high))
    return shares


def fill_gaps(printed: list[float | None], start: float) -> list[float]:
    """Give each gap the last percentage before it."""
    filled = []
    for percent in printed:
        start = start if percent is None else percent
        filled.append(start)
    return filled


def count_gaps(printed: list[float | None]) -> int:
    """Count how many gaps a list starts with."""
    for index, percent in enumerate(printed):
        if percent is not None:
            return index
    return len(printed)


def add_shares(ingredients: list[Ingredient]) -> list[Ingredient]:
    """Give every ingredient its share, if the label prints enough to tell."""
    shares = estimate_shares([ingredient.percent for ingredient in ingredients])
    if shares is None:
        return ingredients
    return [
        divide_share(ingredient, share)
        for ingredient, share in zip(ingredients, shares, strict=True)
    ]


def divide_share(ingredient: Ingredient, share: Share) -> Ingredient:
    """Divide an ingredient's share over the things in its brackets."""
    children = []
    for child in ingredient.children:
        if child.percent is None:
            # The third thing in brackets can be at most a third of the total.
            part = Share(low=0, high=share.high / child.position)
        else:
            # A percentage in brackets can be a part of the whole packet or a part
            # of the brackets. We can't tell which, so the range covers both.
            low = share.low * child.percent / 100
            high = share.high * child.percent / 100
            if child.percent <= share.high:
                high = child.percent
            part = Share(low=low, high=high)
        children.append(divide_share(child, part))
    return ingredient.model_copy(update={"share": share, "children": children})
