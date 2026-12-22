SEPARATORS = ",;"
OPENING = "([{"
CLOSING = ")]}"


def find_unclosed_brackets(text: str) -> set[int]:
    """Return the positions of opening brackets that are never closed."""
    open_positions: list[int] = []
    for index, char in enumerate(text):
        if char in OPENING:
            open_positions.append(index)
        elif char in CLOSING and open_positions:
            open_positions.pop()
    return set(open_positions)


def split_ingredients(text: str) -> list[str]:
    """Split on commas and semicolons that are not inside brackets."""
    unclosed = find_unclosed_brackets(text)
    parts: list[str] = []
    current = ""
    depth = 0

    for index, char in enumerate(text):
        if char in SEPARATORS and depth == 0:
            parts.append(current)
            current = ""
            continue
        if char in OPENING and index not in unclosed:
            depth += 1
        elif char in CLOSING and depth > 0:
            depth -= 1
        current += char
    parts.append(current)

    cleaned = [part.strip(" \t\n.") for part in parts]
    return [part for part in cleaned if part]